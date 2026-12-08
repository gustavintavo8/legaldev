"""Qué parte del índice y de la consulta cabe en la ventana del modelo de embeddings (0.5.3).

El modelo de embeddings (``app.corpus.EMBEDDING_MODEL``) solo lee los primeros
``max_seq_length`` tokens de cada texto y descarta el resto sin avisar. Este script mide cuánto
se pierde, sin cambiar nada:

* lee ``max_seq_length`` del modelo y cuántos tokens especiales añade su tokenizador;
* cuenta, con ese tokenizador, qué parte de los fragmentos del índice supera la ventana, en
  total y por documento, y qué parte de sus tokens queda fuera;
* para cada caso de la batería de regresión (``tools/eval_cases.yaml``) construye la consulta
  con ``app.rag._build_query`` y anota cuántos tokens tiene, en qué carácter y en qué campo
  del cuestionario se corta, y qué campos quedan enteros fuera;
* lo mismo para los cinco cuestionarios con que se midieron los tokens por informe
  (``tools/medir_latencia_mcp.py`` con la marca de aquella ejecución, ``MARCA_TOKENS``);
* y para dos cuestionarios opuestos (``OPUESTO_A``, el mínimo, y ``OPUESTO_B``, con todo:
  menores, datos de salud, IA, empresa, colegiado…) que comparten la descripción, con el
  coseno entre los vectores de sus dos consultas y si lo que el modelo llega a leer de las
  dos es el mismo texto. Con dos descripciones largas del mismo proyecto, dentro del máximo
  de 500 caracteres del cuestionario (``DESCRIPCION_EN_PROSA``, en lenguaje llano, y
  ``DESCRIPCION_TECNICA``, con la pila técnica, que ocupa más tokens por carácter), y, de
  control, con la corta de la batería.

Solo mide. No cambia la consulta ni la recuperación: ``_build_query`` y ``_retrieve`` quedan
como estaban, y lo que haya que hacer con el resultado se decide aparte.

Mide el vector del modelo de embeddings, no el reordenador. ``_retrieve`` pasa la misma
consulta, como texto, al CrossEncoder (``app.reranker``), que tiene su propia ventana (512
tokens para el par consulta + fragmento) y ordena todos los candidatos: los campos que quedan
fuera del vector no influyen en qué candidatos trae la búsqueda por similitud ni en las
inyecciones, pero sí en ese orden. Esa ventana no se mide aquí.

Solo lectura y sin red. El índice no se abre: se copia a una carpeta temporal y se lee la
copia (Chroma abre la base en escritura), y el SHA-256 de ``chroma.sqlite3`` se comprueba
antes y después. El modelo se carga de la caché local de Hugging Face con
``HF_HUB_OFFLINE=1`` y ``TRANSFORMERS_OFFLINE=1``; si no está, falla, y con ``--con-red`` se
deja que lo descargue. No llama a Groq: ``GROQ_API_KEY`` solo se rellena con un valor falso
si no está en el entorno, para poder importar ``app.rag``, y no se usa. El JSON no lleva texto
del corpus, solo recuentos; de las consultas lleva el principio de lo que queda fuera, que
sale de este fichero, de la batería y de ``tools/medir_latencia_mcp.py``.

Cómo se cuenta. Un texto ocupa sus tokens más los especiales del tokenizador; cabe si la suma
no pasa de ``max_seq_length``. Los fragmentos se cuentan como se indexaron: con los saltos de
línea cambiados por espacios, que es lo que hace ``HuggingFaceEmbeddings`` antes de codificar.
El carácter de corte es donde empieza el primer token que no cabe; como comprobación, el
coseno entre el vector de la consulta entera y el de la consulta recortada en ese carácter
tiene que ser 1. Si no lo es, o si el modelo no codifica de un texto largo los primeros
``max_seq_length`` tokens del tokenizador (``entorno.truncado``), el script escribe el JSON,
lo dice por la salida de error y sale con 1 (``fallos_de_autocomprobacion``). Los tramos de la consulta se reconocen por las frases de ``_build_query``
(``FRASES``): si esa función gana una frase o cambia alguna, el tramo sale como
``desconocido`` y la prueba ``test_segmentos_cover_every_query_with_known_fields`` falla.

Uso, desde la raíz del repositorio (hace falta el índice, ``make ingest``):

    uv run python tools/medir_ventana_embeddings.py [--indice chroma_db] [--con-red]
        [--salida docs/mcp/embeddings/resultado-AAAA-MM-DD-<commit>.json]

Por defecto guarda en ``docs/mcp/embeddings/resultado-AAAA-MM-DD-<commit>.json`` y nunca
sobrescribe un resultado: el destino se comprueba antes de cargar nada. El commit es el corto
de ``HEAD``, y el resultado anota si lo que se mide (``MEDIDO``: ``app/``, el índice, la
batería y los cuestionarios de la medición de tokens) tenía cambios sin confirmar: con esa
lista vacía, el commit identifica lo medido aunque este script todavía no esté en él.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gc
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any, Protocol

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

CARPETA = RAIZ / "docs" / "mcp" / "embeddings"
BATERIA = RAIZ / "tools" / "eval_cases.yaml"
# La de app.main.CHROMA_COLLECTION (una prueba lo comprueba): importar app.main aquí cargaría
# la aplicación entera.
COLECCION = "legaldev"
LOTE = 512

# La marca de docs/mcp/tokens/resultado-2026-11-20-155c009.json: con ella,
# tools.medir_latencia_mcp.cuestionarios da los cuestionarios de aquella medición.
MARCA_TOKENS = "9f1286a9"
# Lo que se mide, para anotar si tenía cambios sin confirmar respecto al commit.
MEDIDO = ("app", "chroma_db", "tools/eval_cases.yaml", "tools/medir_latencia_mcp.py")

DESCRIPCION_CORTA = "App de gestión de tareas"
# El mismo proyecto contado de dos maneras. Lo que llena la ventana son los tokens, no los
# caracteres: los nombres de tecnologías se parten en más tokens que la prosa.
DESCRIPCION_EN_PROSA = (
    "Plataforma para que los clubes deportivos de barrio organicen sus temporadas: "
    "inscripción de equipos, calendario de partidos, reserva de pistas municipales, actas "
    "arbitrales y clasificaciones. Cada club tiene un panel para gestionar plantillas, cuotas "
    "y comunicados a las familias, y la federación comarcal consulta estadísticas agregadas "
    "de participación. Incluye una aplicación para móviles con avisos de cambios de horario, "
    "resultados en directo y un tablón de anuncios por categoría"
)
DESCRIPCION_TECNICA = (
    "Plataforma SaaS multi-tenant para clubes deportivos de barrio: backend en FastAPI con "
    "PostgreSQL y Redis, desplegado en Kubernetes (AWS eu-west-1) con CI/CD en GitHub "
    "Actions; frontend en Next.js con TypeScript y app móvil en React Native. Calendario de "
    "partidos, reserva de pistas, actas arbitrales y clasificaciones en tiempo real por "
    "WebSockets; avisos push con Firebase, panel de estadísticas con Grafana, exportación a "
    "CSV y PDF, e integración por API REST y webhooks con la federación comarcal"
)
DESCRIPCIONES: tuple[tuple[str, str], ...] = (
    ("larga_en_prosa", DESCRIPCION_EN_PROSA),
    ("larga_tecnica", DESCRIPCION_TECNICA),
    ("corta", DESCRIPCION_CORTA),
)

# Dos cuestionarios opuestos con la misma descripción: en el primero no se activa nada; en el
# segundo, todo lo que añade una frase a la consulta.
OPUESTO_A: dict[str, Any] = {
    "tipo_proyecto": "app_web",
    "descripcion_breve": DESCRIPCION_CORTA,
    "tiene_usuarios_registrados": False,
    "acceso_publico": False,
    "tipos_datos_personales": ["ninguno"],
    "usuarios_menores": False,
    "usuarios_ue": False,
    "transferencia_datos_terceros": False,
    "usa_ia": False,
    "tipo_ia": None,
    "usa_cookies": False,
    "monetizacion": None,
    "contenido_digital": False,
    "ccaa": "Madrid",
    "es_empresa": False,
    "colegiado": None,
}
OPUESTO_B: dict[str, Any] = {
    "tipo_proyecto": "ecommerce",
    "descripcion_breve": DESCRIPCION_CORTA,
    "tiene_usuarios_registrados": True,
    "acceso_publico": True,
    "tipos_datos_personales": ["salud", "biometricos", "financieros", "ubicacion"],
    "usuarios_menores": True,
    "usuarios_ue": True,
    "transferencia_datos_terceros": True,
    "usa_ia": True,
    "tipo_ia": "agentes",
    "usa_cookies": True,
    "monetizacion": "suscripcion",
    "contenido_digital": True,
    "ccaa": "Cataluña",
    "es_empresa": True,
    "colegiado": True,
}

# Las frases que añade app.rag._build_query después de la descripción, en su orden, y el campo
# del cuestionario del que sale cada una. usa_cookies y acceso_publico no añaden ninguna.
FRASES: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (campo, re.compile(patron))
    for campo, patron in (
        ("tipo_proyecto", r"Se trata de [^.]+\."),
        ("tiene_usuarios_registrados", r"Tiene usuarios registrados con cuentas\."),
        (
            "tipos_datos_personales",
            r"Trata datos personales: [^.]+\."
            r" Obligaciones de protección de datos, RGPD, privacidad\.",
        ),
        (
            "usuarios_menores",
            r"Usuarios menores de edad: requiere protección reforzada\.",
        ),
        (
            "usuarios_ue",
            r"Presta servicio a usuarios de la Unión Europea\."
            r" Aplicación del Reglamento General de Protección de Datos \(RGPD\)\.",
        ),
        (
            "transferencia_datos_terceros",
            r"Transfiere datos personales a terceros o países terceros\.",
        ),
        (
            "usa_ia",
            r"Incorpora inteligencia artificial de tipo [^.]+\."
            r" Normativa sobre IA, EU AI Act, responsabilidad algoritmos\.",
        ),
        ("monetizacion", r"Modelo de monetización: [^.]+\."),
        ("contenido_digital", r"Ofrece contenido digital a consumidores\."),
        (
            "es_empresa",
            r"Es una empresa \(persona jurídica\)\. Obligaciones como responsable del"
            r" tratamiento empresarial, registro de actividades de tratamiento\."
            r"|Es un desarrollador individual o autónomo \(persona física\)\.",
        ),
        (
            "colegiado",
            r"El responsable es un ingeniero informático colegiado\."
            r" Obligaciones del Código Ético y Deontológico del CCII\."
            r" Responsabilidad deontológica profesional\.",
        ),
        ("ccaa", r"Comunidad Autónoma: [^.]+\. Cumplimiento legal en España\."),
    )
)


class Modelo(Protocol):
    """Lo que el script necesita del modelo de embeddings. ``tramos`` y ``contar`` son del
    tokenizador sin truncar y sin tokens especiales; ``vector`` codifica como la aplicación
    (truncando)."""

    nombre: str
    max_seq_length: int
    especiales: int

    def contar(self, textos: list[str]) -> list[int]: ...

    def tramos(self, texto: str) -> list[tuple[int, int]]: ...

    def vector(self, texto: str) -> list[float]: ...


# --------------------------------------------------------------------------------------
# Un texto y la ventana
# --------------------------------------------------------------------------------------


def preparar(texto: str) -> str:
    """El texto como lo codifica ``HuggingFaceEmbeddings``: sin saltos de línea. No cambia la
    longitud, así que las posiciones valen para el original."""
    return texto.replace("\n", " ")


def _corte(tramos: Sequence[tuple[int, int]], caben: int) -> tuple[int, int | None]:
    """Tokens que quedan fuera y carácter donde empieza el primero de ellos."""
    fuera = max(0, len(tramos) - caben)
    if not fuera:
        return 0, None
    anterior = tramos[caben - 1][1] if caben > 0 else 0
    return fuera, max(tramos[caben][0], anterior)


def coseno(a: Sequence[float], b: Sequence[float]) -> float | None:
    """Coseno entre dos vectores; ``None`` si alguno es nulo."""
    norma = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    if not norma:
        return None
    return sum(x * y for x, y in zip(a, b, strict=True)) / norma


def _redondeado(valor: float | None) -> float | None:
    return None if valor is None else round(valor, 6)


# --------------------------------------------------------------------------------------
# Fragmentos del índice
# --------------------------------------------------------------------------------------


def _porcentaje(parte: int, total: int) -> float | None:
    return round(100 * parte / total, 1) if total else None


def _percentil(ordenados: Sequence[int], p: int) -> int | None:
    if not ordenados:
        return None
    return ordenados[max(0, math.ceil(p / 100 * len(ordenados)) - 1)]


def _resumen_fragmentos(contenido: list[int], modelo: Modelo) -> dict[str, Any]:
    """Recuento de una lista de fragmentos, dados sus tokens de contenido."""
    caben = modelo.max_seq_length - modelo.especiales
    fuera = [max(0, n - caben) for n in contenido]
    return {
        "fragmentos": len(contenido),
        "superan": sum(f > 0 for f in fuera),
        "porcentaje": _porcentaje(sum(f > 0 for f in fuera), len(contenido)),
        "max_tokens": max(contenido) + modelo.especiales if contenido else None,
        "tokens_de_contenido": sum(contenido),
        "tokens_de_contenido_fuera": sum(fuera),
        "porcentaje_de_contenido_fuera": _porcentaje(sum(fuera), sum(contenido)),
    }


def medir_fragmentos(modelo: Modelo, docs: Iterable[tuple[str, str]]) -> dict[str, Any]:
    """Qué parte de los fragmentos supera la ventana, en total y por documento.

    ``docs`` son pares (documento, texto del fragmento). ``superan`` cuenta los fragmentos
    con más tokens (contando los especiales) que ``max_seq_length``; ``tokens_de_contenido``
    no cuenta los especiales, y ``tokens_de_contenido_fuera`` son los que el modelo no llega
    a leer. Los documentos van del más afectado al menos; a igualdad, por nombre.
    """
    pares = list(docs)
    contenido: list[int] = []
    for i in range(0, len(pares), LOTE):
        contenido.extend(
            modelo.contar([preparar(texto) for _, texto in pares[i : i + LOTE]])
        )
    por_documento: dict[str, list[int]] = {}
    for (documento, _), n in zip(pares, contenido, strict=True):
        por_documento.setdefault(documento, []).append(n)
    ordenados = sorted(n + modelo.especiales for n in contenido)
    filas = [
        {"documento": documento, **_resumen_fragmentos(tokens, modelo)}
        for documento, tokens in por_documento.items()
    ]
    filas.sort(key=lambda f: (-f["porcentaje"], f["documento"]))
    return {
        "total": {
            **_resumen_fragmentos(contenido, modelo),
            "percentiles_tokens": {
                f"p{p}": _percentil(ordenados, p) for p in (50, 90, 99)
            },
        },
        "por_documento": filas,
    }


# --------------------------------------------------------------------------------------
# La consulta y sus campos
# --------------------------------------------------------------------------------------


def cargar_bateria(ruta: Path = BATERIA) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """El cuestionario base y los casos de la batería de regresión del evaluador."""
    import yaml

    with ruta.open(encoding="utf-8") as f:
        datos = yaml.safe_load(f)
    return datos["base_input"], datos["cases"]


def _frase_en(consulta: str, pos: int) -> tuple[str, int] | None:
    for campo, patron in FRASES:
        encontrada = patron.match(consulta, pos)
        if encontrada:
            return campo, encontrada.end()
    return None


def segmentos(consulta: str, descripcion: str) -> list[dict[str, Any]]:
    """Los tramos de la consulta y el campo del cuestionario del que sale cada uno.

    Tramos contiguos que cubren la consulta entera: cada uno acaba donde empieza el
    siguiente. El primero es la descripción; los demás, las frases de ``FRASES``. Lo que no
    se reconoce sale con el campo ``desconocido``.
    """
    inicio_frases = len(descripcion) + 1
    if not consulta.startswith(descripcion + "."):
        return [{"campo": "desconocido", "inicio": 0, "fin": len(consulta)}]
    comienzos: list[tuple[str, int]] = [("descripcion_breve", 0)]
    pos = inicio_frases
    while pos < len(consulta):
        if consulta[pos] == " ":
            pos += 1
            continue
        frase = _frase_en(consulta, pos)
        if frase:
            comienzos.append((frase[0], pos))
            pos = frase[1]
            continue
        # Hasta la siguiente frase conocida (o el final): no se sabe de qué campo es.
        siguiente = len(consulta)
        for candidata in range(pos + 1, len(consulta)):
            if consulta[candidata - 1] == " " and _frase_en(consulta, candidata):
                siguiente = candidata
                break
        comienzos.append(("desconocido", pos))
        pos = siguiente
    finales = [inicio for _, inicio in comienzos[1:]] + [len(consulta)]
    return [
        {"campo": campo, "inicio": inicio, "fin": fin}
        for (campo, inicio), fin in zip(comienzos, finales, strict=True)
    ]


def medir_consulta(modelo: Modelo, cuestionario: Any) -> dict[str, Any]:
    """Tokens de la consulta de un cuestionario, por campo, y dónde la corta la ventana."""
    from app.rag import _build_query

    consulta = _build_query(cuestionario)
    tokens = modelo.tramos(preparar(consulta))
    fuera, caracter = _corte(tokens, modelo.max_seq_length - modelo.especiales)
    tramos = [
        {**t, "tokens": sum(t["inicio"] <= ini < t["fin"] for ini, _ in tokens)}
        for t in segmentos(consulta, cuestionario.descripcion_breve)
    ]
    corte = None
    if caracter is not None:
        corte = {
            "caracter": caracter,
            "campo": next(
                t["campo"] for t in tramos if t["inicio"] <= caracter < t["fin"]
            ),
            "campos_enteros_fuera": [
                t["campo"] for t in tramos if t["inicio"] >= caracter
            ],
            "lo_primero_que_queda_fuera": consulta[caracter : caracter + 80],
            "coseno_con_la_consulta_recortada": _redondeado(
                coseno(modelo.vector(consulta), modelo.vector(consulta[:caracter]))
            ),
        }
    return {
        "caracteres": len(consulta),
        "caracteres_descripcion": len(cuestionario.descripcion_breve),
        "tokens": len(tokens) + modelo.especiales,
        "cabe": not fuera,
        "tokens_fuera": fuera,
        "tramos": tramos,
        "corte": corte,
    }


def _leido(consulta: str, medida: dict[str, Any]) -> str:
    """La parte de la consulta que el modelo llega a leer."""
    corte = medida["corte"]
    return consulta if corte is None else consulta[: corte["caracter"]]


def medir_opuestos(modelo: Modelo) -> dict[str, Any]:
    """Los dos cuestionarios opuestos con la misma descripción (``DESCRIPCIONES``): la medida
    de cada consulta, el coseno entre sus dos vectores y si lo que el modelo lee de las dos
    es el mismo texto (entonces los dos vectores son el mismo, no solo parecidos)."""
    from app.models import QuestionnaireInput
    from app.rag import _build_query

    resultado: dict[str, Any] = {}
    for nombre, descripcion in DESCRIPCIONES:
        a = QuestionnaireInput(**{**OPUESTO_A, "descripcion_breve": descripcion})
        b = QuestionnaireInput(**{**OPUESTO_B, "descripcion_breve": descripcion})
        consulta_a, consulta_b = _build_query(a), _build_query(b)
        medida_a, medida_b = medir_consulta(modelo, a), medir_consulta(modelo, b)
        resultado[nombre] = {
            "caracteres": len(descripcion),
            "a": medida_a,
            "b": medida_b,
            "coseno": _redondeado(
                coseno(modelo.vector(consulta_a), modelo.vector(consulta_b))
            ),
            "mismo_texto_en_la_ventana": _leido(consulta_a, medida_a)
            == _leido(consulta_b, medida_b),
        }
    return resultado


def cuestionarios_de_tokens() -> list[dict[str, Any]]:
    """Los cuestionarios de la medición de tokens por informe del 20/11/2026: los cinco
    proyectos de ``tools/medir_latencia_mcp.py`` con la marca de aquella ejecución en la
    descripción. Cada caso lleva su ``label`` y el cuestionario entero en ``overrides``, como
    los de la batería."""
    from tools.medir_latencia_mcp import PROYECTOS, cuestionarios

    return [
        {"label": f"{i}-{cuestionario['tipo_proyecto']}", "overrides": cuestionario}
        for i, cuestionario in enumerate(
            cuestionarios(len(PROYECTOS), MARCA_TOKENS), start=1
        )
    ]


def _resumen_consultas(casos: list[dict[str, Any]]) -> dict[str, Any]:
    tokens = [c["tokens"] for c in casos]
    cortados = [c for c in casos if not c["cabe"]]
    return {
        "casos": len(casos),
        "se_cortan": len(cortados),
        "tokens_min": min(tokens, default=None),
        "tokens_max": max(tokens, default=None),
        "tokens_fuera_max": max((c["tokens_fuera"] for c in casos), default=None),
        "campo_donde_se_corta": dict(Counter(c["corte"]["campo"] for c in cortados)),
        "campos_enteros_fuera": dict(
            Counter(
                campo for c in cortados for campo in c["corte"]["campos_enteros_fuera"]
            )
        ),
    }


# --------------------------------------------------------------------------------------
# Medición
# --------------------------------------------------------------------------------------


def ejecutar(
    modelo: Modelo,
    docs: Iterable[tuple[str, str]],
    base: dict[str, Any],
    casos: list[dict[str, Any]],
    *,
    commit: str = "desconocido",
    fecha: str | None = None,
    indice: dict[str, Any] | None = None,
    entorno: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """El resultado completo, a partir del modelo, los fragmentos y la batería."""
    from app.models import QuestionnaireInput

    def medir_casos(
        lista: list[dict[str, Any]], comun: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return [
            {
                "caso": caso["label"],
                **medir_consulta(
                    modelo,
                    QuestionnaireInput(**{**comun, **(caso.get("overrides") or {})}),
                ),
            }
            for caso in lista
        ]

    filas = medir_casos(casos, base)
    filas_tokens = medir_casos(cuestionarios_de_tokens(), {})
    return {
        "fecha": fecha or dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "commit": commit,
        "modelo": {
            "nombre": modelo.nombre,
            "max_seq_length": modelo.max_seq_length,
            "tokens_especiales": modelo.especiales,
            "tokens_de_contenido_que_caben": modelo.max_seq_length - modelo.especiales,
        },
        "entorno": entorno or {},
        "indice": indice or {},
        "metodo": {
            "alcance": (
                "Solo mide: no cambia la consulta ni la recuperación "
                "(app.rag._build_query y _retrieve quedan como estaban)."
            ),
            "tokens": (
                "Los del tokenizador del modelo, sin truncar, más sus tokens "
                "especiales; un texto cabe si no pasa de max_seq_length."
            ),
            "fragmentos": (
                "El texto de cada fragmento del índice, con los saltos de línea "
                "cambiados por espacios, como lo codifica HuggingFaceEmbeddings."
            ),
            "consulta": (
                "app.rag._build_query sobre cada cuestionario; los tramos se reconocen "
                "por sus frases y el corte es el carácter donde empieza el primer token "
                "que no cabe."
            ),
            "coseno": (
                "Entre los vectores normalizados que da el modelo (los de la "
                "aplicación); coseno_con_la_consulta_recortada compara la consulta "
                "entera con la recortada en el carácter de corte y tiene que ser 1."
            ),
            "medicion_de_tokens": (
                "Los cinco cuestionarios de tools/medir_latencia_mcp.py con la marca de "
                "docs/mcp/tokens/resultado-2026-11-20-155c009.json en la descripción: las "
                "consultas de aquella medición."
            ),
            "opuestos": (
                "OPUESTO_A y OPUESTO_B de este script con la misma descripción: dos "
                "largas del mismo proyecto (DESCRIPCION_EN_PROSA y DESCRIPCION_TECNICA) "
                "y, de control, la de la batería. mismo_texto_en_la_ventana dice si lo "
                "que el modelo lee de las dos consultas es el mismo texto."
            ),
        },
        "fragmentos": medir_fragmentos(modelo, docs),
        "consultas": {
            "bateria": {
                "descripcion": base.get("descripcion_breve"),
                "resumen": _resumen_consultas(filas),
                "casos": filas,
            },
            "medicion_de_tokens": {
                "marca": MARCA_TOKENS,
                "resumen": _resumen_consultas(filas_tokens),
                "casos": filas_tokens,
            },
            "opuestos": medir_opuestos(modelo),
        },
    }


# --------------------------------------------------------------------------------------
# Índice y modelo reales
# --------------------------------------------------------------------------------------


def sha256(ruta: Path) -> str:
    resumen = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            resumen.update(bloque)
    return resumen.hexdigest()


def leer_indice(ruta: Path) -> list[tuple[str, str]]:
    """(documento, texto) de cada fragmento del índice, leídos de una copia temporal.

    Chroma abre ``chroma.sqlite3`` en escritura y puede modificarlo: se copia la carpeta y se
    abre la copia, sin función de embeddings (no hace falta el modelo para leer). El
    documento es el ``source`` del fragmento sin la extensión.
    """
    import chromadb

    pares: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory(
        prefix="legaldev-indice-", ignore_cleanup_errors=True
    ) as tmp:
        copia = Path(tmp) / "chroma_db"
        shutil.copytree(ruta, copia)
        cliente = chromadb.PersistentClient(path=str(copia))
        coleccion = cliente.get_collection(COLECCION, embedding_function=None)
        total = coleccion.count()
        for desde in range(0, total, 2000):
            lote = coleccion.get(
                limit=2000, offset=desde, include=["documents", "metadatas"]
            )
            for texto, metadatos in zip(
                lote["documents"], lote["metadatas"], strict=True
            ):
                fuente = str((metadatos or {}).get("source") or "desconocido")
                pares.append((fuente.removesuffix(".pdf"), texto or ""))
        # Suelta la base antes de borrar la copia (en Windows no se puede borrar abierta).
        del coleccion
        try:
            cliente._system.stop()
        except Exception:  # pragma: no cover - depende de la versión de Chroma
            pass
        del cliente
        gc.collect()
    return pares


def _identidad_del_indice(ruta: Path) -> dict[str, Any]:
    version = ruta / ".corpus_version"
    meta = ruta / ".index_meta.json"
    modelo = None
    if meta.exists():
        try:
            modelo = json.loads(meta.read_text(encoding="utf-8")).get("embedding_model")
        except ValueError:
            modelo = None
    return {
        "corpus_version": version.read_text(encoding="utf-8").strip()
        if version.exists()
        else None,
        "embedding_model": modelo,
    }


class ModeloReal:
    """El modelo de la aplicación, cargado igual que en ``app.main.load_engine``."""

    def __init__(self) -> None:  # pragma: no cover - carga el modelo de verdad
        import transformers
        from langchain_huggingface import HuggingFaceEmbeddings

        from app.corpus import EMBEDDING_MODEL

        # Sin el aviso de «secuencia más larga que el máximo»: aquí se cuenta sin truncar.
        transformers.logging.set_verbosity_error()
        self._embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL, encode_kwargs={"normalize_embeddings": True}
        )
        self._st = self._embeddings._client
        self._tokenizador = self._st.tokenizer
        self.nombre = EMBEDDING_MODEL
        self.max_seq_length = int(self._st.max_seq_length)
        self.especiales = int(self._tokenizador.num_special_tokens_to_add(pair=False))

    def contar(self, textos: list[str]) -> list[int]:  # pragma: no cover
        codificados = self._tokenizador(
            textos, add_special_tokens=False, truncation=False
        )
        return [len(ids) for ids in codificados["input_ids"]]

    def tramos(self, texto: str) -> list[tuple[int, int]]:  # pragma: no cover
        codificado = self._tokenizador(
            texto,
            add_special_tokens=False,
            truncation=False,
            return_offsets_mapping=True,
        )
        return [(int(a), int(b)) for a, b in codificado["offset_mapping"]]

    def vector(self, texto: str) -> list[float]:  # pragma: no cover
        return [float(x) for x in self._embeddings.embed_query(texto)]

    def comprobar(self) -> dict[str, Any]:  # pragma: no cover
        """Que el modelo trunca como cuenta el script: de un texto largo, lo que codifica
        son ``max_seq_length`` tokens y los de contenido son los primeros del tokenizador."""
        texto = preparar(DESCRIPCION_EN_PROSA + ". " + DESCRIPCION_EN_PROSA)
        caben = self.max_seq_length - self.especiales
        # tokenize está en desuso desde sentence-transformers 5; preprocess es su relevo.
        codificar = getattr(self._st, "preprocess", None) or self._st.tokenize
        del_modelo = [int(i) for i in codificar([texto])["input_ids"][0]]
        sin_truncar = self._tokenizador(
            texto, add_special_tokens=False, truncation=False
        )["input_ids"]
        fin = len(del_modelo) - (self.especiales - 1)
        return {
            "tokens_que_codifica_de_un_texto_largo": len(del_modelo),
            "son_los_primeros_del_tokenizador": del_modelo[1:fin]
            == [int(i) for i in sin_truncar[:caben]],
        }


def _versiones() -> dict[str, str | None]:
    from importlib import metadata

    versiones: dict[str, str | None] = {}
    for paquete in (
        "sentence-transformers",
        "transformers",
        "tokenizers",
        "langchain-huggingface",
        "chromadb",
    ):
        try:
            versiones[paquete] = metadata.version(paquete)
        except metadata.PackageNotFoundError:
            versiones[paquete] = None
    return versiones


# --------------------------------------------------------------------------------------
# Programa
# --------------------------------------------------------------------------------------


def _commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "desconocido"


def sin_confirmar() -> list[str] | None:
    """Ficheros de lo que se mide (``MEDIDO``) con cambios respecto al commit, según
    ``git status``; ``None`` si no se puede preguntar a git. Vacía, el commit del resultado
    identifica el código, la batería y el índice medidos."""
    try:
        salida = subprocess.run(
            ["git", "status", "--porcelain", "--", *MEDIDO],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return sorted(linea[3:] for linea in salida.splitlines() if linea.strip())


def destino(
    salida: Path | None, fecha: dt.date, commit: str, *, carpeta: Path | None = None
) -> Path:
    """``salida`` o ``resultado-AAAA-MM-DD-<commit>.json`` en ``carpeta`` (por defecto,
    ``docs/mcp/embeddings``). Lanza ``FileExistsError`` si ya existe: nunca se sobrescribe."""
    ruta = (
        salida or (carpeta or CARPETA) / f"resultado-{fecha.isoformat()}-{commit}.json"
    )
    if ruta.exists():
        raise FileExistsError(
            f"{ruta} ya existe y no se sobrescribe un resultado; elige otro con --salida"
        )
    return ruta


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--indice", type=Path, default=RAIZ / "chroma_db", help="carpeta del índice"
    )
    ap.add_argument(
        "--salida", type=Path, default=None, help="fichero JSON del resultado"
    )
    ap.add_argument(
        "--con-red",
        action="store_true",
        help="no fuerza el modo sin red de Hugging Face (deja descargar el modelo)",
    )
    return ap


# Por debajo de esto, el vector de la consulta entera y el de la recortada no son el mismo.
COSENO_MINIMO = 0.9999


def _cosenos_con_la_recortada(nodo: Any) -> Iterable[float | None]:
    if isinstance(nodo, dict):
        for clave, valor in nodo.items():
            if clave == "coseno_con_la_consulta_recortada":
                yield valor
            else:
                yield from _cosenos_con_la_recortada(valor)
    elif isinstance(nodo, list):
        for valor in nodo:
            yield from _cosenos_con_la_recortada(valor)


def fallos_de_autocomprobacion(
    resultado: dict[str, Any], max_seq_length: int
) -> list[str]:
    """Lo que no cuadra entre cómo cuenta el script y lo que hace el modelo; vacío si todo
    cuadra.

    Las cifras del resultado suponen que el modelo lee los primeros ``max_seq_length``
    tokens del tokenizador y nada más. Se comprueba de dos maneras, y si alguna falla el
    script sale con 1: una versión nueva de sentence-transformers o del tokenizador que
    truncara de otro modo dejaría las cifras sin base.
    """
    fallos = []
    truncado = resultado["entorno"]["truncado"]
    if truncado is not None:
        codifica = truncado["tokens_que_codifica_de_un_texto_largo"]
        if codifica != max_seq_length:
            fallos.append(
                f"tokens_que_codifica_de_un_texto_largo es {codifica} y "
                f"max_seq_length, {max_seq_length}"
            )
        if not truncado["son_los_primeros_del_tokenizador"]:
            fallos.append(
                "son_los_primeros_del_tokenizador es falso: el modelo no lee los "
                "tokens que cuenta el script"
            )
    cosenos = list(_cosenos_con_la_recortada(resultado["consultas"]))
    malos = [c for c in cosenos if c is None or c < COSENO_MINIMO]
    if malos:
        peor = min((c for c in malos if c is not None), default=None)
        fallos.append(
            f"coseno_con_la_consulta_recortada no es 1 en {len(malos)} de "
            f"{len(cosenos)} consultas cortadas (el menor, {peor}): el corte que "
            "calcula el script no es el del modelo"
        )
    return fallos


def _relativa(ruta: Path) -> str:
    try:
        return ruta.resolve().relative_to(RAIZ).as_posix()
    except ValueError:
        return ruta.name


def main(
    argv: list[str] | None = None,
    *,
    cargar_modelo: Callable[[], Modelo] | None = None,
    leer: Callable[[Path], list[tuple[str, str]]] = leer_indice,
) -> int:
    args = _parser().parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        try:  # nombres de documentos y consultas con tildes, también en una consola cp1252
            flujo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    base_de_datos = args.indice / "chroma.sqlite3"
    if not base_de_datos.exists():
        print(f"No hay índice en {args.indice}: ejecuta make ingest.", file=sys.stderr)
        return 2
    commit = _commit()
    try:  # antes de cargar nada
        fichero = destino(args.salida, dt.date.today(), commit)
    except FileExistsError as exc:
        print(exc, file=sys.stderr)
        return 2

    # Antes de importar nada de Hugging Face ni de app: sin red, y sin la clave del .env (el
    # entorno manda sobre el .env; aquí no se llama a Groq).
    if not args.con_red:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ.setdefault("GROQ_API_KEY", "medida-sin-llm")
    os.environ.setdefault("LOG_LEVEL", "WARNING")

    antes = sha256(base_de_datos)
    docs = leer(args.indice)
    intacto = sha256(base_de_datos) == antes
    print(
        f"Índice: {len(docs)} fragmentos de {len({d for d, _ in docs})} documentos",
        file=sys.stderr,
    )
    try:
        modelo = (cargar_modelo or ModeloReal)()
    except Exception as exc:
        print(
            f"No se pudo cargar el modelo de embeddings ({type(exc).__name__}). Si no "
            "está en la caché local de Hugging Face, repite con --con-red.",
            file=sys.stderr,
        )
        return 1
    print(
        f"Modelo: {modelo.nombre}, max_seq_length {modelo.max_seq_length}, "
        f"{modelo.especiales} tokens especiales",
        file=sys.stderr,
    )
    comprobar = getattr(modelo, "comprobar", None)
    base, casos = cargar_bateria()
    resultado = ejecutar(
        modelo,
        docs,
        base,
        casos,
        commit=commit,
        indice={
            "ruta": _relativa(args.indice),
            **_identidad_del_indice(args.indice),
            "fragmentos": len(docs),
            "documentos": len({d for d, _ in docs}),
            "sha256_chroma_sqlite3": antes,
            "intacto": intacto,
            "lectura": "de una copia temporal de la carpeta; el original no se abre",
        },
        entorno={
            "sin_red": not args.con_red,
            "cambios_sin_confirmar_en_lo_medido": sin_confirmar(),
            "versiones": _versiones(),
            "truncado": comprobar() if comprobar else None,
        },
    )
    fichero.parent.mkdir(parents=True, exist_ok=True)
    with fichero.open("x", encoding="utf-8") as f:
        f.write(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n")
    opuestos = resultado["consultas"]["opuestos"]
    print(
        json.dumps(
            {
                "modelo": resultado["modelo"],
                "fragmentos": resultado["fragmentos"]["total"],
                "bateria": resultado["consultas"]["bateria"]["resumen"],
                "medicion_de_tokens": resultado["consultas"]["medicion_de_tokens"][
                    "resumen"
                ],
                "opuestos": {
                    nombre: {
                        "coseno": medida["coseno"],
                        "mismo_texto_en_la_ventana": medida[
                            "mismo_texto_en_la_ventana"
                        ],
                        "tokens": [medida["a"]["tokens"], medida["b"]["tokens"]],
                        "corte": [
                            (medida[x]["corte"] or {}).get("campo") for x in ("a", "b")
                        ],
                    }
                    for nombre, medida in opuestos.items()
                },
                "indice_intacto": intacto,
            },
            ensure_ascii=False,
        )
    )
    print(f"Resultado: {fichero}", file=sys.stderr)
    fallos = fallos_de_autocomprobacion(resultado, modelo.max_seq_length)
    for fallo in fallos:
        print(f"Autocomprobación fallida: {fallo}.", file=sys.stderr)
    if fallos:
        print(
            "Las cifras de ese resultado no valen: el modelo no trunca como cuenta "
            "el script.",
            file=sys.stderr,
        )
    return 0 if intacto and not fallos else 1


if __name__ == "__main__":
    raise SystemExit(main())
