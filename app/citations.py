"""Verificación determinista de citas: ¿cada cita textual del informe existe en los fragmentos?

El SYSTEM_PROMPT exige citas literales; este módulo comprueba que lo sean. La comparación
ignora mayúsculas, comillas, guiones y TODO el espacio en blanco, porque el texto extraído
de los PDFs contiene artefactos ("tratamient o", "prot ecci ón") y saltos de línea con guion
que el LLM corrige al citar.
"""

import re
import unicodedata
from pathlib import Path

from app.models import CitationStats

MIN_SEGMENT_CHARS = 12
MAX_REPORTED_CHARS = 120
# Fracción de un segmento que puede sobrar o faltar en CADA extremo sin dejar de
# considerarlo literal. Medido en producción (2026-09-12): 4 de 12 citas reales
# fallaban por un punto final que añade el LLM ("…utilizarlos." frente a
# "…utilizarlos los espacios") o por una palabra cortada en el borde del chunk
# ("los organismos…" frente a un chunk que empieza en "organismos…"). El núcleo
# del segmento sigue teniendo que coincidir exactamente: una paráfrasis en medio
# o una cita ajena al contexto siguen sin verificarse.
BOUNDARY_TOLERANCE = 0.10

# Línea de blockquote individual — se recorre línea a línea (no re.MULTILINE
# sobre todo el texto) para poder agrupar líneas consecutivas en un párrafo.
_BLOCKQUOTE_LINE_RE = re.compile(r"^\s*>\s?(.*)$")
# Primera comilla de apertura … última comilla de cierre seguida de guion (— – -).
# (.+) exige contenido no vacío: una cita vacía > "" — X no debe contar como cita.
_QUOTED_BEFORE_DASH_RE = re.compile(r"[\"“«](.+)[\"”»]\s*[—–-]")
_QUOTED_RE = re.compile(r"[\"“«](.+)[\"”»]")
_OPENING_QUOTE_RE = re.compile(r"[\"“«]")
# Un "marcador de atribución": comilla de cierre + guion, con espacio opcional
# entre medias. Precalculado una sola vez por párrafo en _split_paragraph para
# no re-escanear un prefijo cada vez más grande por cada comilla suelta.
_ATTRIBUTION_RE = re.compile(r"[\"”»]\s*[—–-]")
_ELLIPSIS_RE = re.compile(r"\[\s*(?:\.\.\.|…)\s*\]|\.\.\.|…")
# Espacio en blanco, comillas, guiones, "|" (separador de chunks — ver
# verify_citations) y caracteres invisibles (ZWSP/ZWNJ/ZWJ/word joiner/BOM) que
# el texto extraído de PDFs a veces intercala dentro de una misma palabra.
# Guiones Unicode que el modelo escribe donde el PDF tiene «-» (U+2011, que NFKC convierte en
# U+2010; U+2012, U+2212 y U+2043): sin ellos, una cita literal partida por un guion de
# corte de línea no se verificaba (prueba con Claude Code, 06/11/2026).
# Y la barra invertida: las citas se verifican sobre el texto saneado (RNF-20), que lleva
# una delante de «<», «[», «@», el «&» de una referencia, «://», «//» y «www.»
# (app/sanitize.py, paso 3). Sin quitarla, una cita literal con «[...]» o con una URL
# dejaba de verificarse. La web repite estas reglas en legaldev-web/src/lib/citations.ts.
_STRIP_RE = re.compile(r"[\s\"“”«»'‘’\-‐‑‒−⁃–—­|​‌‍⁠﻿\\]+")


def _split_paragraph(paragraph: str) -> list[str]:
    """Divide un párrafo que junta varias líneas de blockquote en un tramo por cita.

    Solo se invoca desde extract_quotes cuando el párrafo se formó uniendo 2+
    líneas físicas (ver más abajo) — es decir, solo para deshacer la unión
    cuando esas líneas contenían en realidad citas independientes, no para
    citas que ya vivían en una única línea (ese caso conserva el comportamiento
    histórico, ver el comentario en extract_quotes).

    Recorre las posiciones de comilla de apertura; corta justo antes de una
    comilla si el tramo acumulado hasta ahí YA es una cita completa (comilla
    … comilla + guion) — si no, sigue acumulando, para no partir una cita que
    el ajuste de línea del LLM dejó a medias.

    Los marcadores de atribución (comilla de cierre + guion) se precalculan
    UNA VEZ para todo el párrafo y se recorren con un puntero que solo avanza
    (`mi`), en vez de repetir _QUOTED_BEFORE_DASH_RE.search sobre un prefijo
    `paragraph[start:pos]` cada vez más largo por cada comilla suelta que no
    llega a completar una cita — eso último es O(n²) o peor (una respuesta con
    miles de comillas sueltas sin guion podía tardar minutos). Con el puntero,
    el trabajo total es O(len(paragraph) + nº de comillas).
    """
    positions = [m.start() for m in _OPENING_QUOTE_RE.finditer(paragraph)]
    if not positions:
        return [paragraph]
    # (marker_start, marker_end) de cada "comilla de cierre + guion" del párrafo.
    markers = [(m.start(), m.end()) for m in _ATTRIBUTION_RE.finditer(paragraph)]
    spans: list[str] = []
    start = positions[0]
    mi = 0
    for pos in positions[1:]:
        # Un marcador solo completa una cita que ABRE en `start` si su propia
        # comilla de cierre (marker_start) deja hueco para el contenido no
        # vacío que exige _QUOTED_BEFORE_DASH_RE — es decir, marker_start >=
        # start + 2 (comilla de apertura + ≥1 carácter de contenido). Sin este
        # +2, una comilla recta que ABRE una cita nueva y que además viene
        # seguida de un guion (su propio contenido empieza por "—") se contaría
        # a la vez como apertura Y como el cierre de sí misma, cosa que
        # _QUOTED_BEFORE_DASH_RE nunca podría hacer en un único match.
        while mi < len(markers) and markers[mi][0] < start + 2:
            mi += 1
        if mi < len(markers) and markers[mi][1] <= pos:
            spans.append(paragraph[start:pos])
            start = pos
    spans.append(paragraph[start:])
    return spans


def extract_quotes(answer: str) -> list[str]:
    quotes: list[str] = []
    buffer: list[str] = []

    def flush() -> None:
        if not buffer:
            return
        paragraph = " ".join(buffer)
        # _split_paragraph solo entra en juego cuando el párrafo junta 2+ líneas
        # físicas de blockquote — el caso que existe para arreglar: una cita
        # partida en dos líneas por el ajuste de línea del LLM, o dos citas
        # autocontenidas que caen en líneas consecutivas. Un párrafo que
        # siempre fue una única línea física conserva el comportamiento
        # histórico (una sola aplicación de las dos regexes a toda la línea):
        # ver test_verify_same_line_nested_quote_greedy_overcapture_is_pinned
        # para el trade-off documentado de comillas anidadas en una sola línea.
        spans = _split_paragraph(paragraph) if len(buffer) > 1 else [paragraph]
        buffer.clear()
        for span in spans:
            # _QUOTED_BEFORE_DASH_RE can only ever match a span that contains an
            # attribution marker (_ATTRIBUTION_RE) — checking that cheaply first
            # avoids the regex's own catastrophic backtracking on a large span
            # with many quote characters but no dash at all (the same adversarial
            # shape _split_paragraph's marker precomputation exists to handle):
            # without this guard, extract_quotes stayed well over 1s even after
            # _split_paragraph itself became linear, because a never-completing
            # paragraph is returned as ONE big unsplit span.
            q = None
            if _ATTRIBUTION_RE.search(span):
                q = _QUOTED_BEFORE_DASH_RE.search(span)
            q = q or _QUOTED_RE.search(span)
            if q:
                quotes.append(q.group(1).strip())

    for line in answer.splitlines():
        m = _BLOCKQUOTE_LINE_RE.match(line)
        content = m.group(1).strip() if m else ""
        if content:
            buffer.append(content)
        else:
            flush()
    flush()
    return quotes


def normalize(text: str) -> str:
    return _STRIP_RE.sub("", unicodedata.normalize("NFKC", text)).casefold()


def _segment_found(segment: str, corpus: str) -> bool:
    """¿Aparece el segmento (normalizado) en el corpus, exacto o recortando los extremos?

    Primero containment exacto. Si falla, se prueba a recortar hasta
    BOUNDARY_TOLERANCE del segmento por cada extremo (a chars al inicio, b al
    final), sin que el núcleo baje de MIN_SEGMENT_CHARS. Coste: como mucho
    (tol+1)² búsquedas de subcadena en C sobre el corpus — milisegundos.
    """
    if segment in corpus:
        return True
    tol = int(len(segment) * BOUNDARY_TOLERANCE)
    for a in range(tol + 1):
        for b in range(tol + 1):
            if a == 0 and b == 0:
                continue
            core = segment[a : len(segment) - b]
            if len(core) < MIN_SEGMENT_CHARS:
                break
            if core in corpus:
                return True
    return False


def _quote_found(quote: str, corpus: str) -> bool:
    """¿Están en el corpus (normalizado) todos los segmentos de la cita?"""
    segments = [normalize(s) for s in _ELLIPSIS_RE.split(quote)]
    segments = [s for s in segments if len(s) >= MIN_SEGMENT_CHARS]
    return bool(segments) and all(_segment_found(s, corpus) for s in segments)


def verify_citations(answer: str, docs: list) -> CitationStats:
    # La normalización elimina "|", por lo que el separador no puede aparecer
    # dentro de un chunk normalizado: une chunks sin riesgo de falsos positivos
    # en una cita que en realidad abarque dos fragmentos distintos.
    corpus = "|".join(normalize(d.page_content) for d in docs)
    quotes = extract_quotes(answer)
    unverified = [q[:MAX_REPORTED_CHARS] for q in quotes if not _quote_found(q, corpus)]
    return CitationStats(
        total=len(quotes),
        verificadas=len(quotes) - len(unverified),
        no_verificadas=unverified,
    )


_HEADING_RE = re.compile(r"^\s*#{2,3}\s+(.+?)\s*$", re.MULTILINE)
_NO_ALNUM_RE = re.compile(r"[\W_]+")
# Palabras del nombre largo, a cada lado del corto, que bastan para atribuirle una aparición
# del corto: «adecuación al» delante de «RGPD» o «de tratamientos» detrás.
_PALABRAS_DE_CONTEXTO = 2


def _palabras(texto: str) -> list[str]:
    """Las palabras de un nombre o de un encabezado (letras y dígitos), sin mayúsculas ni
    tildes.

    Las tildes se pliegan (NFKD y fuera las marcas que combinan) porque el nombre de un
    documento del índice puede no llevarlas («IA Agentica desde la perspectiva de
    proteccion de datos - AEPD») y el modelo las pone en el encabezado. Solo aquí, donde se
    comparan nombres de normativas: la verificación de citas usa ``normalize``.
    """
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_marcas = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return [p for p in _NO_ALNUM_RE.split(sin_marcas.casefold()) if p]


def _clave(texto: str) -> str:
    """Las palabras de ``_palabras`` seguidas, sin nada entre ellas: «Guía de cookies
    (AEPD)» y «Guia de cookies - AEPD» dan la misma clave."""
    return "".join(_palabras(texto))


class _Nombres:
    """Los nombres que pueden aparecer en un encabezado, preparados una vez por informe.

    ``por_longitud`` son (nombre, clave) de clave más larga a más corta. ``contextos`` dice,
    para cada nombre cuyas palabras están dentro de las de otro más largo, con qué palabras
    aparece dentro de él: (nombre largo, las de delante, las de detrás), ya como clave y
    con ``_PALABRAS_DE_CONTEXTO`` palabras como mucho por lado.
    """

    def __init__(self, nombres: list[str]) -> None:
        palabras = {nombre: _palabras(nombre) for nombre in dict.fromkeys(nombres)}
        claves = {nombre: "".join(p) for nombre, p in palabras.items() if p}
        self.por_longitud = sorted(claves.items(), key=lambda par: -len(par[1]))
        self.contextos: dict[str, list[tuple[str, str, str]]] = {}
        for corto in claves:
            for largo in claves:
                for antes, despues in _contextos(palabras[corto], palabras[largo]):
                    self.contextos.setdefault(corto, []).append((largo, antes, despues))


def _contextos(corto: list[str], largo: list[str]) -> list[tuple[str, str]]:
    """Con qué palabras delante y detrás aparece ``corto`` dentro de ``largo``."""
    n, k = len(corto), _PALABRAS_DE_CONTEXTO
    if n >= len(largo):
        return []
    return [
        ("".join(largo[max(0, i - k) : i]), "".join(largo[i + n : i + n + k]))
        for i in range(len(largo) - n + 1)
        if largo[i : i + n] == corto
    ]


def _nombradas_en_encabezado(encabezado: str, nombres: _Nombres) -> set[str]:
    """Nombres de ``nombres`` que nombra un encabezado, ya como clave.

    Se buscan de nombre más largo a más corto, y cada tramo del encabezado cuenta para un
    solo nombre: «rgpd» dentro de «adecuacionalrgpddetratamientosqueincorporaniaaepd» es
    parte del nombre de la guía de la AEPD y no nombra el RGPD. Hasta la 0.5.2 bastaba con
    que el nombre fuera subcadena, y un informe que solo desarrollaba la guía daba el RGPD
    por desarrollado (revisión del 21/11/2026). Una sección conjunta («## RGPD y LOPDGDD»)
    sigue nombrando las dos, porque ningún nombre está dentro del otro.

    El modelo no siempre copia el nombre entero («## Guía de adecuación al RGPD (AEPD)»).
    Por eso una aparición del nombre corto con las palabras que lo rodean dentro del largo
    («adecuación al» delante o «de tratamientos» detrás; basta un lado) se atribuye al
    largo: nombra la guía y no el RGPD. Sin ese contexto («## Obligaciones del RGPD»)
    nombra el corto.

    Los tramos ya contados se marcan en una máscara del tamaño del encabezado, y tras una
    aparición aceptada la búsqueda sigue desde su final: el coste crece con la longitud del
    encabezado y no con el cuadrado del número de apariciones (se ejecuta en el bucle de
    eventos, y el saneado no acorta un encabezado repetitivo).
    """
    ocupado = bytearray(len(encabezado))
    nombradas: set[str] = set()
    for nombre, clave in nombres.por_longitud:
        contextos = nombres.contextos.get(nombre, ())
        inicio = encabezado.find(clave)
        while inicio != -1:
            fin = inicio + len(clave)
            if ocupado.find(1, inicio, fin) != -1:
                inicio = encabezado.find(clave, inicio + 1)
                continue
            ocupado[inicio:fin] = b"\x01" * len(clave)
            nombradas.add(
                next(
                    (
                        largo
                        for largo, antes, despues in contextos
                        if (antes and encabezado.endswith(antes, 0, inicio))
                        or (despues and encabezado.startswith(despues, fin))
                    ),
                    nombre,
                )
            )
            inicio = encabezado.find(clave, fin)
    return nombradas


def normativas_sin_desarrollar(
    answer: str, docs: list, normativas: list[str]
) -> list[str]:
    """Normativas detectadas a las que el informe no dedica sección, en su orden.

    En las pruebas con Claude Code (06/11/2026) el informe dejaba sin desarrollar normativas
    que el propio resultado daba por detectadas (el RGPD, la EU AI Act), y el asistente tenía
    que consultarlas aparte. Una normativa cuenta como desarrollada si el informe tiene un
    encabezado (``##`` o ``###``) que la nombra (solo letras y dígitos, sin tildes), o al
    menos una cita literal que se verifica en sus propios fragmentos. Sin tocar el prompt ni
    la recuperación: solo lo señala.

    Un nombre que aparece en un encabezado como parte del de otro documento no cuenta
    (``_nombradas_en_encabezado``). Los otros documentos son las demás normativas detectadas
    y los de los fragmentos recuperados (``docs``): ``normativas`` solo lleva los que tienen
    dos fragmentos o más, y una guía recuperada con uno también tiene su nombre.

    Límite: se comparan nombres, no temas. Un encabezado que no lleva el nombre de la
    normativa («## Protección de datos») no la da por desarrollada, y uno que lleva el
    nombre corto con el contexto del largo («## Adecuación al RGPD y a la LOPDGDD», con la
    guía recuperada) se atribuye al largo. En los dos casos el error es un aviso de más, no
    uno de menos, y la cita verificada lo evita.
    """
    recuperados = [Path(d.metadata.get("source", "")).stem for d in docs]
    nombres = _Nombres([*normativas, *(stem for stem in recuperados if stem)])
    con_encabezado: set[str] = set()
    for encabezado in _HEADING_RE.findall(answer):
        con_encabezado |= _nombradas_en_encabezado(_clave(encabezado), nombres)
    citas = extract_quotes(answer)
    pendientes: list[str] = []
    for stem in normativas:
        if stem in con_encabezado:
            continue
        corpus = "|".join(
            normalize(d.page_content)
            for d in docs
            if Path(d.metadata.get("source", "")).stem == stem
        )
        if corpus and any(_quote_found(q, corpus) for q in citas):
            continue
        pendientes.append(stem)
    return pendientes
