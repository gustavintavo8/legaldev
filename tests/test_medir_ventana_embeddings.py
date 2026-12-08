"""Script de la ventana del modelo de embeddings (tools/medir_ventana_embeddings.py, 0.5.3).

Lo ejecuta el autor con el modelo real, que tiene en la caché local. Aquí se prueba con
dobles y sin red: un modelo que trocea por espacios y trunca como el real (los tokens que
caben en ``max_seq_length`` contando los especiales), fragmentos escritos a mano y un índice
de Chroma de tres fragmentos creado en ``tmp_path`` con sus vectores, sin modelo.

Lo que no usa dobles es ``rag._build_query``: los tramos de la consulta se sacan de la
consulta real, y una prueba falla si aparece una frase que el script no sabe a qué campo del
cuestionario pertenece.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.models import QuestionnaireInput  # noqa: E402
from app.rag import _build_query  # noqa: E402
from tools import medir_ventana_embeddings as mve  # noqa: E402

CAMPOS_EN_ORDEN = [
    "descripcion_breve",
    "tipo_proyecto",
    "tiene_usuarios_registrados",
    "tipos_datos_personales",
    "usuarios_menores",
    "usuarios_ue",
    "transferencia_datos_terceros",
    "usa_ia",
    "monetizacion",
    "contenido_digital",
    "es_empresa",
    "colegiado",
    "ccaa",
]


# Las variables que main escribe en os.environ (sin red, clave falsa y nivel de registro).
VARIABLES_DE_MAIN = (
    "HF_HUB_OFFLINE",
    "TRANSFORMERS_OFFLINE",
    "GROQ_API_KEY",
    "LOG_LEVEL",
)


def _entorno_de_main() -> dict[str, str | None]:
    return {variable: os.environ.get(variable) for variable in VARIABLES_DE_MAIN}


@pytest.fixture(scope="module", autouse=True)
def _el_modulo_no_deja_entorno():
    """Revisión de la 0.5.3: las pruebas de main dejaban HF_HUB_OFFLINE, TRANSFORMERS_OFFLINE
    y LOG_LEVEL fijadas para el resto de la sesión, y lo que se ejecutara después (y sus
    subprocesos) corría sin red y con otro nivel de registro según el orden. Si una prueba
    de este fichero vuelve a dejarlas, falla aquí."""
    antes = _entorno_de_main()
    yield
    assert _entorno_de_main() == antes


@pytest.fixture(autouse=True)
def _entorno_como_estaba():
    """Devuelve las variables de main a como estaban al acabar cada prueba. A mano y no con
    monkeypatch.delenv, que no anota nada si la variable no existía y por tanto no quitaría
    la que main crea."""
    antes = _entorno_de_main()
    yield
    for variable, valor in antes.items():
        if valor is None:
            os.environ.pop(variable, None)
        else:
            os.environ[variable] = valor


class ModeloFalso:
    """Un token por palabra (separadas por espacios), dos especiales, y un vector que es la
    bolsa de las palabras que caben en la ventana: dos textos que coinciden en esas palabras
    dan el mismo vector, como en un modelo que trunca."""

    nombre = "modelo-falso"
    especiales = 2

    def __init__(self, max_seq_length: int) -> None:
        self.max_seq_length = max_seq_length
        self.codificados: list[str] = []

    def tramos(self, texto: str) -> list[tuple[int, int]]:
        return [(m.start(), m.end()) for m in re.finditer(r"\S+", texto)]

    def contar(self, textos: list[str]) -> list[int]:
        return [len(self.tramos(t)) for t in textos]

    def vector(self, texto: str) -> list[float]:
        self.codificados.append(texto)
        caben = self.max_seq_length - self.especiales
        v = [0.0] * 97
        for a, b in self.tramos(texto)[:caben]:
            v[zlib.crc32(texto[a:b].encode()) % 97] += 1.0
        return v


def _cuestionario(**cambios) -> QuestionnaireInput:
    """El cuestionario base de la batería, con los cambios que se pidan."""
    base, _ = mve.cargar_bateria()
    return QuestionnaireInput(**{**base, **cambios})


# ------------------------------------------------------------------- un texto y la ventana


def test_preparar_replaces_newlines_like_the_embeddings_wrapper():
    """HuggingFaceEmbeddings cambia los saltos de línea por espacios antes de codificar: los
    fragmentos se cuentan como se indexaron."""
    assert mve.preparar("uno\ndos\n\ntres") == "uno dos  tres"


# ------------------------------------------------------------------------------ fragmentos


def test_fragmentos_counts_total_and_per_document():
    modelo = ModeloFalso(max_seq_length=6)  # caben 4 palabras
    docs = [
        ("RGPD", "a b c"),
        ("RGPD", "a b c d e f g h i j"),  # 10 palabras: 6 fuera
        ("LSSI", "a b c d"),  # justo lo que cabe: no supera
        ("LSSI", "a\nb\nc\nd\ne"),  # 5 palabras separadas por saltos: 1 fuera
        ("Guía", "a"),
    ]

    resultado = mve.medir_fragmentos(modelo, docs)

    assert resultado["total"] == {
        "fragmentos": 5,
        "superan": 2,
        "porcentaje": 40.0,
        "max_tokens": 12,  # 10 palabras y 2 especiales
        "tokens_de_contenido": 23,
        "tokens_de_contenido_fuera": 7,
        "porcentaje_de_contenido_fuera": round(100 * 7 / 23, 1),
        "percentiles_tokens": {"p50": 6, "p90": 12, "p99": 12},
    }
    por_documento = {d["documento"]: d for d in resultado["por_documento"]}
    assert set(por_documento) == {"RGPD", "LSSI", "Guía"}
    assert por_documento["RGPD"]["fragmentos"] == 2
    assert por_documento["RGPD"]["superan"] == 1
    assert por_documento["RGPD"]["porcentaje"] == 50.0
    assert por_documento["RGPD"]["max_tokens"] == 12
    assert por_documento["LSSI"]["superan"] == 1
    assert por_documento["Guía"]["superan"] == 0
    assert por_documento["Guía"]["porcentaje"] == 0.0
    # De más a menos afectado; a igualdad, por nombre.
    assert [d["documento"] for d in resultado["por_documento"]] == [
        "LSSI",
        "RGPD",
        "Guía",
    ]


def test_fragmentos_of_an_empty_index():
    resultado = mve.medir_fragmentos(ModeloFalso(6), [])
    assert resultado["total"]["fragmentos"] == 0
    assert resultado["total"]["porcentaje"] is None
    assert resultado["por_documento"] == []


# ------------------------------------------------------------------ tramos de la consulta


def _todas_las_consultas() -> list[tuple[str, QuestionnaireInput]]:
    base, casos = mve.cargar_bateria()
    consultas = [
        (c["label"], QuestionnaireInput(**{**base, **(c.get("overrides") or {})}))
        for c in casos
    ]
    for nombre, opuesto in (("a", mve.OPUESTO_A), ("b", mve.OPUESTO_B)):
        for etiqueta, descripcion in mve.DESCRIPCIONES:
            consultas.append(
                (
                    f"{nombre}-{etiqueta}",
                    QuestionnaireInput(**{**opuesto, "descripcion_breve": descripcion}),
                )
            )
    for caso in mve.cuestionarios_de_tokens():
        consultas.append((caso["label"], QuestionnaireInput(**caso["overrides"])))
    return consultas


def test_the_battery_is_the_one_of_the_evaluator():
    base, casos = mve.cargar_bateria()
    assert len(casos) >= 13
    assert base["descripcion_breve"] == mve.DESCRIPCION_CORTA


def test_segmentos_cover_every_query_with_known_fields():
    """Si ``_build_query`` gana una frase o cambia el principio de alguna, el script ya no
    sabe a qué campo pertenece ese tramo: esta prueba lo avisa."""
    for nombre, inp in _todas_las_consultas():
        consulta = _build_query(inp)
        tramos = mve.segmentos(consulta, inp.descripcion_breve)

        assert tramos[0]["campo"] == "descripcion_breve", nombre
        assert tramos[0]["inicio"] == 0, nombre
        assert tramos[-1]["fin"] == len(consulta), nombre
        for anterior, siguiente in zip(tramos, tramos[1:]):
            assert anterior["fin"] == siguiente["inicio"], nombre
        campos = [t["campo"] for t in tramos]
        assert "desconocido" not in campos, (nombre, campos)
        assert campos == [c for c in CAMPOS_EN_ORDEN if c in campos], nombre


def test_segmentos_of_the_fullest_questionnaire_name_every_field():
    inp = QuestionnaireInput(**mve.OPUESTO_B)
    tramos = mve.segmentos(_build_query(inp), inp.descripcion_breve)
    assert [t["campo"] for t in tramos] == CAMPOS_EN_ORDEN
    consulta = _build_query(inp)
    textos = {t["campo"]: consulta[t["inicio"] : t["fin"]].strip() for t in tramos}
    assert textos["descripcion_breve"] == inp.descripcion_breve + "."
    assert textos["usa_ia"].startswith("Incorpora inteligencia artificial")
    assert textos["ccaa"].startswith("Comunidad Autónoma:")


def test_segmentos_mark_what_they_do_not_know():
    tramos = mve.segmentos("Descripción. Una frase que nadie conoce.", "Descripción")
    assert [t["campo"] for t in tramos] == ["descripcion_breve", "desconocido"]


def test_the_opposites_differ_in_the_fields_and_share_the_description():
    a, b = QuestionnaireInput(**mve.OPUESTO_A), QuestionnaireInput(**mve.OPUESTO_B)
    assert a.descripcion_breve == b.descripcion_breve == mve.DESCRIPCION_CORTA
    assert (a.usa_ia, a.usa_cookies, a.usuarios_menores) == (False, False, False)
    assert (b.usa_ia, b.usa_cookies, b.usuarios_menores) == (True, True, True)
    assert b.colegiado is True and b.es_empresa is True
    # Dos descripciones largas del mismo proyecto, dentro del máximo del cuestionario (500).
    assert 400 <= len(mve.DESCRIPCION_EN_PROSA) <= 500
    assert 400 <= len(mve.DESCRIPCION_TECNICA) <= 500
    assert [nombre for nombre, _ in mve.DESCRIPCIONES] == [
        "larga_en_prosa",
        "larga_tecnica",
        "corta",
    ]


def test_the_token_measurement_questionnaires_are_those_of_its_result():
    """Los cinco proyectos de ``tools/medir_latencia_mcp.py`` con la marca que quedó escrita
    en el resultado de la medición de tokens: las consultas de aquella ejecución."""
    medicion = json.loads(
        (
            mve.RAIZ / "docs" / "mcp" / "tokens" / "resultado-2026-11-20-155c009.json"
        ).read_text(encoding="utf-8")
    )
    assert mve.MARCA_TOKENS == medicion["marca"]

    casos = mve.cuestionarios_de_tokens()

    assert len(casos) == len(medicion["informes"]) == 5
    assert [c["label"] for c in casos] == [
        "1-app_web",
        "2-ecommerce",
        "3-saas",
        "4-app_movil",
        "5-api",
    ]
    for i, caso in enumerate(casos, start=1):
        descripcion = QuestionnaireInput(**caso["overrides"]).descripcion_breve
        assert descripcion.endswith(f"Medición de latencia {mve.MARCA_TOKENS}-{i}.")


# ---------------------------------------------------------------------- consulta y campos


def test_medir_consulta_says_in_which_field_the_query_is_cut():
    inp = _cuestionario(descripcion_breve="Gestor de tareas")  # 3 palabras
    consulta = _build_query(inp)
    assert consulta.startswith("Gestor de tareas. Se trata de aplicación web. Tiene")
    # Caben 3 de la descripción y 2 de «Se trata de aplicación web.»
    modelo = ModeloFalso(max_seq_length=5 + 2)

    medida = mve.medir_consulta(modelo, inp)

    assert medida["caracteres_descripcion"] == len("Gestor de tareas")
    assert medida["tokens"] == len(consulta.split()) + 2
    assert medida["cabe"] is False
    corte = medida["corte"]
    assert corte["caracter"] == consulta.index("de aplicación web.")
    assert corte["campo"] == "tipo_proyecto"
    assert corte["campos_enteros_fuera"][0] == "tiene_usuarios_registrados"
    assert corte["campos_enteros_fuera"][-1] == "ccaa"
    assert "descripcion_breve" not in corte["campos_enteros_fuera"]
    assert corte["lo_primero_que_queda_fuera"].startswith("de aplicación web.")
    # El vector de la consulta entera y el de la recortada en ese carácter son el mismo.
    assert corte["coseno_con_la_consulta_recortada"] == 1.0


def test_medir_consulta_cut_inside_the_description_leaves_every_field_out():
    inp = _cuestionario(descripcion_breve=mve.DESCRIPCION_EN_PROSA)
    medida = mve.medir_consulta(ModeloFalso(max_seq_length=20), inp)
    assert medida["corte"]["campo"] == "descripcion_breve"
    assert medida["corte"]["campos_enteros_fuera"] == [
        c for c in CAMPOS_EN_ORDEN[1:] if c in [t["campo"] for t in medida["tramos"]]
    ]


def test_medir_consulta_that_fits_has_no_cut():
    medida = mve.medir_consulta(ModeloFalso(max_seq_length=500), _cuestionario())
    assert medida["cabe"] is True
    assert medida["tokens_fuera"] == 0
    assert medida["corte"] is None


def test_coseno():
    assert mve.coseno([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert mve.coseno([1.0, 0.0], [0.0, 2.0]) == 0.0
    assert mve.coseno([1.0, 1.0], [1.0, 0.0]) == pytest.approx(2**-0.5)
    assert mve.coseno([0.0, 0.0], [1.0, 0.0]) is None


def test_opposites_with_a_long_description_get_the_same_vector():
    """Lo que mide el script: si la ventana se acaba dentro de la descripción, dos
    cuestionarios opuestos dan el mismo vector; si todo cabe, no."""
    pequeno = mve.medir_opuestos(ModeloFalso(max_seq_length=20))
    for nombre, descripcion in mve.DESCRIPCIONES[:2]:
        medida = pequeno[nombre]
        assert medida["caracteres"] == len(descripcion)
        assert medida["a"]["corte"]["campo"] == "descripcion_breve"
        assert medida["b"]["corte"]["campo"] == "descripcion_breve"
        assert medida["mismo_texto_en_la_ventana"] is True
        assert medida["coseno"] == 1.0

    grande = mve.medir_opuestos(ModeloFalso(max_seq_length=2000))
    assert set(grande) == {"larga_en_prosa", "larga_tecnica", "corta"}
    for medida in grande.values():
        assert medida["a"]["cabe"] is True and medida["b"]["cabe"] is True
        assert medida["mismo_texto_en_la_ventana"] is False
        assert medida["coseno"] < 1.0
    assert grande["corta"]["caracteres"] == len(mve.DESCRIPCION_CORTA)


def test_opposites_cut_after_the_description_do_not_read_the_same_text():
    """Si el corte cae en los campos, lo que el modelo lee de cada consulta ya no coincide:
    el coseno es alto porque comparten la descripción, pero no es 1."""
    palabras = len(mve.DESCRIPCION_EN_PROSA.split())
    modelo = ModeloFalso(max_seq_length=palabras + 8 + 2)  # la descripción y 8 palabras

    medida = mve.medir_opuestos(modelo)["larga_en_prosa"]

    assert medida["a"]["corte"]["campo"] == "es_empresa"
    assert medida["b"]["corte"]["campo"] == "tiene_usuarios_registrados"
    assert medida["mismo_texto_en_la_ventana"] is False
    assert 0.9 < medida["coseno"] < 1.0


# ------------------------------------------------------------------------------ resultado


def test_ejecutar_builds_a_serializable_result():
    modelo = ModeloFalso(max_seq_length=40)
    base, casos = mve.cargar_bateria()

    resultado = mve.ejecutar(
        modelo,
        [("RGPD", "a b c"), ("LSSI", " ".join("x" * 60))],
        base,
        casos,
        commit="abc1234",
        fecha="2026-12-08T00:00:00+00:00",
        indice={"ruta": "chroma_db", "corpus_version": "v1"},
    )

    json.dumps(resultado, ensure_ascii=False)
    assert resultado["fecha"] == "2026-12-08T00:00:00+00:00"
    assert resultado["commit"] == "abc1234"
    assert resultado["modelo"] == {
        "nombre": "modelo-falso",
        "max_seq_length": 40,
        "tokens_especiales": 2,
        "tokens_de_contenido_que_caben": 38,
    }
    assert resultado["indice"]["corpus_version"] == "v1"
    assert resultado["fragmentos"]["total"]["fragmentos"] == 2
    bateria = resultado["consultas"]["bateria"]
    assert [c["caso"] for c in bateria["casos"]] == [c["label"] for c in casos]
    assert bateria["resumen"]["casos"] == len(casos)
    assert bateria["resumen"]["se_cortan"] == sum(
        not c["cabe"] for c in bateria["casos"]
    )
    de_tokens = resultado["consultas"]["medicion_de_tokens"]
    assert de_tokens["marca"] == mve.MARCA_TOKENS
    assert [c["caso"] for c in de_tokens["casos"]] == [
        c["label"] for c in mve.cuestionarios_de_tokens()
    ]
    assert de_tokens["resumen"]["casos"] == 5
    assert set(resultado["consultas"]["opuestos"]) == {
        "larga_en_prosa",
        "larga_tecnica",
        "corta",
    }
    assert "no cambia" in resultado["metodo"]["alcance"]


def test_destino_follows_the_convention_and_never_overwrites(tmp_path):
    ruta = mve.destino(None, dt.date(2026, 12, 8), "abc1234", carpeta=tmp_path)
    assert ruta == tmp_path / "resultado-2026-12-08-abc1234.json"
    ruta.write_text("{}", encoding="utf-8")
    with pytest.raises(FileExistsError):
        mve.destino(None, dt.date(2026, 12, 8), "abc1234", carpeta=tmp_path)
    assert mve.CARPETA == mve.RAIZ / "docs" / "mcp" / "embeddings"


# ---------------------------------------------------------------------------------- índice


def _sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def _indice_de_prueba(carpeta: Path) -> Path:
    import chromadb

    ruta = carpeta / "chroma_db"
    cliente = chromadb.PersistentClient(path=str(ruta))
    coleccion = cliente.create_collection(mve.COLECCION, embedding_function=None)
    coleccion.add(
        ids=["1", "2", "3"],
        embeddings=[[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]],
        documents=["Artículo 1.\nObjeto.", "Artículo 2.", "Primera. Cookies."],
        metadatas=[
            {"source": "RGPD.pdf", "page": 1},
            {"source": "RGPD.pdf", "page": 2},
            {"source": "Guía sobre uso de cookies - AEPD.pdf", "page": 1},
        ],
    )
    (ruta / ".corpus_version").write_text("corpus-de-prueba", encoding="utf-8")
    return ruta


def test_the_collection_is_the_one_of_the_application():
    import app.main as main_module

    assert mve.COLECCION == main_module.CHROMA_COLLECTION


def test_leer_indice_reads_a_copy_and_leaves_the_original_untouched(tmp_path):
    ruta = _indice_de_prueba(tmp_path)
    antes = _sha256(ruta / "chroma.sqlite3")

    docs = sorted(mve.leer_indice(ruta))

    assert docs == [
        ("Guía sobre uso de cookies - AEPD", "Primera. Cookies."),
        ("RGPD", "Artículo 1.\nObjeto."),
        ("RGPD", "Artículo 2."),
    ]
    assert _sha256(ruta / "chroma.sqlite3") == antes


def test_main_writes_the_json_offline_and_does_not_touch_the_index(
    tmp_path, monkeypatch
):
    """De principio a fin con el modelo falso: fuerza el modo sin red de Hugging Face, lee
    el índice de una copia, escribe el JSON con la fecha y el commit, y no lo sobrescribe."""
    ruta = _indice_de_prueba(tmp_path)
    antes = _sha256(ruta / "chroma.sqlite3")
    salida = tmp_path / "resultado.json"
    for variable in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        monkeypatch.setenv(variable, "0")
    argumentos = ["--indice", str(ruta), "--salida", str(salida)]

    codigo = mve.main(argumentos, cargar_modelo=lambda: ModeloFalso(40))

    assert codigo == 0
    assert os.environ["HF_HUB_OFFLINE"] == os.environ["TRANSFORMERS_OFFLINE"] == "1"
    resultado = json.loads(salida.read_text(encoding="utf-8"))
    assert resultado["fragmentos"]["total"]["fragmentos"] == 3
    assert resultado["indice"]["corpus_version"] == "corpus-de-prueba"
    assert resultado["indice"]["sha256_chroma_sqlite3"] == antes
    assert resultado["indice"]["intacto"] is True
    assert resultado["entorno"]["sin_red"] is True
    cambios = resultado["entorno"]["cambios_sin_confirmar_en_lo_medido"]
    assert cambios is None or isinstance(cambios, list)
    assert re.fullmatch(r"[0-9a-f]{7,40}|desconocido", resultado["commit"])
    assert resultado["fecha"].startswith(dt.date.today().isoformat()[:4])
    assert _sha256(ruta / "chroma.sqlite3") == antes

    # Segunda vez con el mismo destino: no sobrescribe y no llega a cargar el modelo.
    def no_cargar():
        raise AssertionError("no debía cargar el modelo")

    assert mve.main(argumentos, cargar_modelo=no_cargar) == 2


def test_main_with_network_allowed_does_not_force_offline(tmp_path, monkeypatch):
    ruta = _indice_de_prueba(tmp_path)
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("TRANSFORMERS_OFFLINE", raising=False)

    codigo = mve.main(
        ["--indice", str(ruta), "--salida", str(tmp_path / "r.json"), "--con-red"],
        cargar_modelo=lambda: ModeloFalso(40),
    )
    assert codigo == 0
    assert "HF_HUB_OFFLINE" not in os.environ


def test_main_without_index_fails_before_loading_the_model(tmp_path):
    def no_cargar():
        raise AssertionError("no debía cargar el modelo")

    codigo = mve.main(
        ["--indice", str(tmp_path / "no-existe"), "--salida", str(tmp_path / "r.json")],
        cargar_modelo=no_cargar,
    )
    assert codigo == 2
    assert not (tmp_path / "r.json").exists()


def test_main_reports_a_model_that_cannot_be_loaded(tmp_path, capsys):
    """Sin el modelo en la caché local (y sin red), el script lo dice y no escribe nada."""
    ruta = _indice_de_prueba(tmp_path)

    def sin_modelo():
        raise OSError("no está en la caché")

    codigo = mve.main(
        ["--indice", str(ruta), "--salida", str(tmp_path / "r.json")],
        cargar_modelo=sin_modelo,
    )

    assert codigo == 1
    assert "--con-red" in capsys.readouterr().err
    assert not (tmp_path / "r.json").exists()


def test_sin_confirmar_lists_the_changed_files_of_what_is_measured(monkeypatch):
    llamadas = []

    def git(orden, **kwargs):
        llamadas.append(orden)
        return subprocess.CompletedProcess(
            orden, 0, stdout="?? tools/eval_cases.yaml\n M app/rag.py\n", stderr=""
        )

    monkeypatch.setattr(mve.subprocess, "run", git)

    assert mve.sin_confirmar() == ["app/rag.py", "tools/eval_cases.yaml"]
    assert llamadas == [["git", "status", "--porcelain", "--", *mve.MEDIDO]]
    assert {"app", "chroma_db", "tools/eval_cases.yaml"} <= set(mve.MEDIDO)


def test_sin_confirmar_without_git_is_none(monkeypatch):
    def sin_git(orden, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(mve.subprocess, "run", sin_git)

    assert mve.sin_confirmar() is None


# ------------------------------------------------- las autocomprobaciones deciden la salida
# Revisión de la 0.5.3: el script decía que el coseno con la consulta recortada «tiene que
# ser 1» y anotaba si el modelo trunca como él cuenta, pero salía con 0 aunque fallaran las
# dos cosas. Si una versión nueva de sentence-transformers cambiara el truncado, publicaría
# cifras sin base con salida correcta.


class ModeloQueNoTrunca(ModeloFalso):
    """Lee el texto entero: la consulta recortada ya no da el mismo vector que la entera."""

    def vector(self, texto: str) -> list[float]:
        v = [0.0] * 97
        for a, b in self.tramos(texto):
            v[zlib.crc32(texto[a:b].encode()) % 97] += 1.0
        return v


class ModeloConComprobacion(ModeloFalso):
    def __init__(self, max_seq_length: int, comprobacion: dict) -> None:
        super().__init__(max_seq_length)
        self._comprobacion = comprobacion

    def comprobar(self) -> dict:
        return self._comprobacion


def _main_con(tmp_path, modelo) -> int:
    ruta = _indice_de_prueba(tmp_path)
    return mve.main(
        ["--indice", str(ruta), "--salida", str(tmp_path / "r.json")],
        cargar_modelo=lambda: modelo,
    )


def test_main_fails_if_the_model_does_not_truncate_where_the_script_says(
    tmp_path, capsys
):
    codigo = _main_con(tmp_path, ModeloQueNoTrunca(40))

    assert codigo == 1
    assert "coseno_con_la_consulta_recortada" in capsys.readouterr().err
    # El JSON se escribe igual: es la evidencia de lo que falló.
    resultado = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert mve.fallos_de_autocomprobacion(resultado, 40)


@pytest.mark.parametrize(
    ("comprobacion", "aviso"),
    [
        (
            {
                "tokens_que_codifica_de_un_texto_largo": 40,
                "son_los_primeros_del_tokenizador": False,
            },
            "son_los_primeros_del_tokenizador",
        ),
        (
            {
                "tokens_que_codifica_de_un_texto_largo": 512,
                "son_los_primeros_del_tokenizador": True,
            },
            "tokens_que_codifica_de_un_texto_largo",
        ),
    ],
    ids=["otros_tokens", "otra_ventana"],
)
def test_main_fails_if_the_truncation_check_fails(
    tmp_path, capsys, comprobacion, aviso
):
    codigo = _main_con(tmp_path, ModeloConComprobacion(40, comprobacion))

    assert codigo == 1
    assert aviso in capsys.readouterr().err


def test_main_succeeds_when_the_truncation_check_holds(tmp_path, capsys):
    bien = {
        "tokens_que_codifica_de_un_texto_largo": 40,
        "son_los_primeros_del_tokenizador": True,
    }
    assert _main_con(tmp_path, ModeloConComprobacion(40, bien)) == 0
    assert "Autocomprobación" not in capsys.readouterr().err


def test_the_versioned_result_passes_its_own_checks():
    """El resultado publicado de la 0.5.3 pasa las dos comprobaciones."""
    ruta = (
        Path(__file__).parent.parent
        / "docs/mcp/embeddings/resultado-2026-12-08-4501765.json"
    )
    resultado = json.loads(ruta.read_text(encoding="utf-8"))
    ventana = resultado["modelo"]["max_seq_length"]
    assert mve.fallos_de_autocomprobacion(resultado, ventana) == []
