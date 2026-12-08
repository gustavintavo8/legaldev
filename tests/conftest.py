import os

os.environ.setdefault("GROQ_API_KEY", "test-key-not-real")
# Las pruebas no deben depender del .env local del desarrollador (con claves o con MCP activado):
# las variables de entorno tienen prioridad sobre el .env en pydantic-settings.
os.environ["API_KEYS"] = ""
os.environ["MCP_ENABLED"] = "false"
os.environ["MCP_API_KEYS"] = ""
os.environ["MCP_ALLOWED_ORIGINS"] = ""
os.environ["MCP_DAILY_LIMIT"] = ""
os.environ["MCP_TOOLS_RATE_LIMIT"] = "60/minute"

from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import pytest


def make_mock_doc():
    doc = MagicMock()
    doc.page_content = (
        "El RGPD establece que los datos personales deben tratarse de forma lícita."
    )
    doc.metadata = {"source": "RGPD.pdf", "doc_type": "normativa_europea"}
    return doc


@pytest.fixture
def mock_doc():
    return make_mock_doc()


@pytest.fixture
def sample_input():
    from app.models import QuestionnaireInput

    return QuestionnaireInput(
        tipo_proyecto="app_web",
        descripcion_breve="Plataforma SaaS para gestión de facturas",
        tiene_usuarios_registrados=True,
        acceso_publico=False,
        tipos_datos_personales=["nombre", "email"],
        usuarios_menores=False,
        usuarios_ue=True,
        transferencia_datos_terceros=False,
        usa_ia=True,
        tipo_ia="generativa",
        usa_cookies=True,
        monetizacion="suscripcion",
        contenido_digital=False,
        ccaa="Asturias",
        es_empresa=False,
        colegiado=None,
    )


@pytest.fixture
def sample_input_dict():
    return {
        "tipo_proyecto": "app_web",
        "descripcion_breve": "Plataforma SaaS para gestión de facturas",
        "tiene_usuarios_registrados": True,
        "acceso_publico": False,
        "tipos_datos_personales": ["nombre", "email"],
        "usuarios_menores": False,
        "usuarios_ue": True,
        "transferencia_datos_terceros": False,
        "usa_ia": True,
        "tipo_ia": "generativa",
        "usa_cookies": True,
        "monetizacion": "suscripcion",
        "contenido_digital": False,
        "ccaa": "Asturias",
        "es_empresa": False,
        "colegiado": None,
    }


@pytest.fixture(autouse=True)
def _isolate_global_state():
    """Reset process-global state between every test.

    Covers the pieces of in-process state that leak between tests:
    - TTL response cache (would cause spurious cache-HIT in unrelated tests)
    - Rate limiter storage (would cause 429s after ~10 calls in the same process)
    - /health/deep result cache (60 s: a test would read the result of the previous one)

    The reranker mock is opt-in — see the mock_reranker fixture. Tests that
    call run_pipeline directly must request mock_reranker explicitly.
    """
    from app import cache as _cache

    _cache.clear()
    yield
    _cache.clear()
    try:
        import app.main as main_module

        main_module.limiter._storage.reset()
        main_module._deep_health_cache.clear()
    except Exception:
        pass


@pytest.fixture(autouse=True)
def _feedback_fuera_del_repositorio(tmp_path, monkeypatch):
    """``POST /v1/feedback`` escribe en ``tmp_path`` y no en el feedback.jsonl de la raíz.

    ``app.main.FEEDBACK_FILE`` es una ruta relativa al directorio de trabajo. Sin esta
    fixture, cada prueba que llama a la ruta sin parchearla añade una línea al fichero del
    repositorio (ignorado por git, así que no se veía). Las pruebas que quieren leer lo
    escrito siguen poniendo su propia ruta encima.
    """
    import app.main as main_module

    monkeypatch.setattr(main_module, "FEEDBACK_FILE", tmp_path / "feedback.jsonl")


@pytest.fixture
def mock_reranker():
    """Opt-in mock for app.reranker.rerank.

    Requested automatically by the client fixture (covers all HTTP-based tests).
    Tests that call run_pipeline directly must request this fixture by name.
    """
    with patch("app.reranker.rerank", side_effect=fake_rerank):
        yield


def fake_rerank(query, docs, top_k):
    """Sustituto del reordenador: conserva el orden de llegada."""
    return docs[:top_k]


@contextmanager
def _patched_app(mock_doc):
    """La aplicación con el índice, los embeddings y Groq simulados (sin red ni disco)."""
    with (
        patch("app.main.HuggingFaceEmbeddings"),
        patch("app.main.Chroma") as mock_chroma_cls,
        patch("app.main.ChatGroq") as mock_groq_cls,
        patch("app.store.read_corpus_version", return_value="abc123def456"),
        patch("app.main._check_groq_model", return_value=True),
        patch("app.reranker.warmup"),
        patch("app.store.read_index_meta", return_value={}),
    ):
        mock_vectorstore = MagicMock()
        mock_vectorstore.similarity_search_with_relevance_scores.return_value = [
            (mock_doc, 0.85)
        ]
        mock_vectorstore._collection.count.return_value = 1234
        mock_vectorstore._collection.get.return_value = {
            "metadatas": [
                {"source": "RGPD.pdf"},
                {"source": "LOPDGDD.pdf"},
                {"source": "RGPD.pdf"},
            ]
        }
        mock_chroma_cls.return_value = mock_vectorstore

        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(
            content="Respuesta de prueba sobre RGPD"
        )
        mock_groq_cls.return_value = mock_llm

        from app.main import app

        yield app


@pytest.fixture
def client(mock_doc, mock_reranker):
    from fastapi.testclient import TestClient

    with _patched_app(mock_doc) as app, TestClient(app) as c:
        yield c


MCP_TEST_KEYS = ("test-key-1", "test-key-2")
MCP_TEST_ORIGIN = "https://legaldev.example"


@pytest.fixture
def mcp_http(mock_doc, mock_reranker):
    """TestClient con /mcp montado: MCP_ENABLED, dos claves de prueba y un origen permitido."""
    from fastapi.testclient import TestClient

    from app import config, mcp_server

    settings = (
        config.settings
    )  # el objeto vigente (tests/test_config.py recarga el módulo)
    with (
        patch.object(settings, "mcp_enabled", True),
        patch.object(settings, "api_keys", ",".join(MCP_TEST_KEYS)),
        patch.object(settings, "mcp_allowed_origins", MCP_TEST_ORIGIN),
        _patched_app(mock_doc) as app,
    ):
        assert mcp_server.mount_if_enabled(app)
        try:
            with TestClient(app) as c:
                yield c
        finally:
            mcp_server.unmount(app)
