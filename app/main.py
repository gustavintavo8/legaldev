import asyncio
import json as _json
import logging
import time as _time
from contextlib import asynccontextmanager
from pathlib import Path
from pathlib import Path as _Path

import httpx
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi import Response as FastAPIResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from prometheus_fastapi_instrumentator import Instrumentator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app import mcp_server as _mcp_server
from app import reranker as _reranker
from app import service, store
from app.config import settings
from app.corpus import EMBEDDING_MODEL
from app.errors import HTTP_STATUS, LegalDevError
from app.middleware import RequestIDMiddleware
from app.models import FeedbackInput, QuestionnaireInput, RAGResponse

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)

CHROMA_COLLECTION = "legaldev"


def _get_real_ip(request: Request) -> str:
    if settings.trust_proxy_headers:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            return xff.split(",")[0].strip()
    return get_remote_address(request)


limiter = Limiter(key_func=_get_real_ip)

GROQ_MODELS_URL = "https://api.groq.com/openai/v1/models"
GROQ_DEPRECATIONS_URL = "https://console.groq.com/docs/deprecations"


def _make_groq_client(model: str, *, max_retries: int | None = None) -> ChatGroq:
    """Cliente de Groq con la configuración de ``settings``.

    ``max_retries`` solo se pasa a ``ChatGroq`` si no es ``None``. ``load_engine`` le da
    ``GROQ_MAX_RETRIES``, vacío por defecto, y así la API conserva los reintentos por defecto
    de ``ChatGroq`` (2, para 429 y 5xx, antes del modelo de respaldo).
    ``docs/mcp/pp18/medir.py`` arranca la API con ``GROQ_MAX_RETRIES=0``, y
    ``tools/medir_tokens.py`` pide 0 directamente, para que cada análisis sea una sola llamada.
    """
    kwargs: dict = {
        "api_key": settings.groq_api_key,
        "model_name": model,
        "timeout": settings.groq_timeout,
        "temperature": settings.groq_temperature,
        "max_tokens": settings.groq_max_tokens,
    }
    # reasoning_effort solo existe en la familia gpt-oss; Groq rechaza el parámetro en otros modelos.
    if settings.groq_reasoning_effort and model.startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = settings.groq_reasoning_effort
    if max_retries is not None:
        kwargs["max_retries"] = max_retries
    return ChatGroq(**kwargs)


def _check_groq_model(api_key: str, model: str, timeout: float = 5.0) -> bool | None:
    """True si Groq sirve *model*, False si no existe (retirado/desconocido), None si no se pudo comprobar.

    Nunca aborta el arranque: un fallo de red en el boot no debe tumbar el servicio.
    """
    try:
        resp = httpx.get(
            f"{GROQ_MODELS_URL}/{model}",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
        )
    except Exception as e:
        logger.warning("Groq model check skipped for %s: %s", model, type(e).__name__)
        return None
    if resp.status_code == 200:
        logger.info("Groq model available: %s", model)
        return True
    if resp.status_code == 404:
        logger.error(
            "Groq model NOT available: %s (HTTP 404). It may have been decommissioned — "
            "see %s and set GROQ_MODEL to a live model.",
            model,
            GROQ_DEPRECATIONS_URL,
        )
        return False
    logger.warning(
        "Groq model check inconclusive for %s: HTTP %d", model, resp.status_code
    )
    return None


# /health/deep (pública, sin clave): tres defensas para que no sirva de palanca contra Groq.
# No genera texto (consulta el catálogo de modelos), guarda el resultado _DEEP_HEALTH_TTL
# segundos y solo deja una comprobación en curso (app.state.deep_health_lock, creado en el
# lifespan); además, cupo por IP, con contador propio en el limitador.
_deep_health_cache: dict = {}
_DEEP_HEALTH_TTL = 60.0
DEEP_HEALTH_RATE_LIMIT = "60/minute"

FEEDBACK_FILE = _Path("feedback.jsonl")


def _verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    key_set = settings.api_key_set
    if not key_set:
        return
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="X-API-Key header required")
    if x_api_key not in key_set:
        raise HTTPException(status_code=403, detail="Invalid API key")


def load_engine(state) -> None:
    """Carga en ``state`` el índice, los embeddings, los clientes de Groq y el reordenador.

    La usan el ``lifespan`` de la aplicación y el servidor MCP por stdio
    (``app/mcp_stdio.py``), para que los dos sirvan el mismo índice con el mismo modelo.
    Síncrona y lenta (carga de modelos en CPU); lanza ``RuntimeError`` si el índice no sirve.
    """
    # Guardia de compatibilidad primero: si el índice es de otro modelo, abortar antes
    # de gastar tiempo cargando embeddings/Chroma/Groq — falla rápido, no a mitad de boot.
    index_meta = store.read_index_meta(settings.chroma_db_path)
    indexed_model = index_meta.get("embedding_model")
    if indexed_model is None:
        logger.warning(
            "Index has no .index_meta.json (index built by an ingest version that did "
            "not write metadata); cannot verify it matches %s",
            EMBEDDING_MODEL,
        )
    elif indexed_model != EMBEDDING_MODEL:
        # Un índice de otro modelo produce scores sin sentido: mejor fallar alto que servir basura.
        raise RuntimeError(
            f"ChromaDB index was built with '{indexed_model}' but the app uses "
            f"'{EMBEDDING_MODEL}'. Re-run 'make ingest'."
        )
    logger.info("Loading embedding model: %s", EMBEDDING_MODEL)
    state.embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL, encode_kwargs={"normalize_embeddings": True}
    )
    logger.info("Connecting to ChromaDB at %s", settings.chroma_db_path)
    state.vectorstore = Chroma(
        persist_directory=settings.chroma_db_path,
        embedding_function=state.embeddings,
        collection_name=CHROMA_COLLECTION,
    )
    logger.info("Initializing Groq client with model %s", settings.groq_model)
    state.groq_client = _make_groq_client(
        settings.groq_model, max_retries=settings.groq_max_retries
    )
    state.groq_fallback_client = (
        _make_groq_client(
            settings.groq_fallback_model, max_retries=settings.groq_max_retries
        )
        if settings.groq_fallback_model
        else None
    )
    if state.groq_fallback_client is not None:
        logger.info("Groq fallback model: %s", settings.groq_fallback_model)
    state.groq_model_available = (
        _check_groq_model(settings.groq_api_key, settings.groq_model)
        if settings.groq_verify_model_on_startup
        else None
    )
    count = store.count(state.vectorstore)
    if count == 0:
        raise RuntimeError(
            f"ChromaDB at '{settings.chroma_db_path}' is empty. Run 'make ingest' first."
        )
    state.indexed_normativas = frozenset(
        Path(s).stem for s in store.list_sources(state.vectorstore)
    )
    logger.info("Indexed normativas: %d unique sources", len(state.indexed_normativas))
    state.corpus_version = store.read_corpus_version(settings.chroma_db_path)
    logger.info("Corpus version: %s", state.corpus_version)
    logger.info("Warming up reranker (%s)", _reranker._MODEL_NAME)
    _reranker.warmup()
    logger.info("LegalDev is ready — %d chunks indexed", count)


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_engine(app.state)
    # Aquí y no al importar: un asyncio.Lock queda ligado al bucle en el que se disputa.
    app.state.deep_health_lock = asyncio.Lock()
    logger.info(
        "Rate limit IP source: %s",
        "X-Forwarded-For (TRUST_PROXY_HEADERS=true)"
        if settings.trust_proxy_headers
        else "direct connection IP (TRUST_PROXY_HEADERS=false)",
    )
    # Servidor MCP en /mcp, solo si la ruta está montada (MCP_ENABLED y claves: MCP_API_KEYS
    # o, si está vacía, API_KEYS).
    async with _mcp_server.serve(app, version=app.version):
        yield


# Versión de LegalDev: la de pyproject.toml y la última sección fechada del CHANGELOG
# (tests/test_version.py). La anuncian «/», el OpenAPI y el servidor MCP (server/discover e
# initialize, por HTTP y por stdio).
VERSION = "0.5.3"

app = FastAPI(
    title="LegalDev",
    version=VERSION,
    description="Asistente RAG de normativa legal para developers en España",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization", "X-API-Key"],
)
app.add_middleware(RequestIDMiddleware)

Instrumentator().instrument(app).expose(app)


async def _legaldev_error_handler(request: Request, exc: LegalDevError) -> JSONResponse:
    """Errores de dominio del motor a la API REST: mismos códigos y textos que el antiguo
    HTTPException de app/rag.py (tab:det-mcp-errores)."""
    return JSONResponse(
        status_code=HTTP_STATUS.get(type(exc), 500), content={"detail": exc.detail}
    )


app.add_exception_handler(LegalDevError, _legaldev_error_handler)


def _normativas_handler(request: Request) -> dict:
    try:
        sources = store.list_sources(request.app.state.vectorstore)
        return {"normativas": sources, "total": len(sources)}
    except Exception:
        return {"normativas": [], "total": 0}


@app.get("/")
def root():
    return {
        "name": "LegalDev",
        "version": app.version,
        "description": "Asistente RAG de normativa legal para developers en España",
    }


@app.get("/health")
def health(request: Request):
    try:
        docs_indexed = store.count(request.app.state.vectorstore)
    except Exception:
        docs_indexed = -1
    return {
        "status": "ok",
        "docs_indexed": docs_indexed,
        "corpus_version": request.app.state.corpus_version,
    }


@app.get("/normativas")
def normativas(request: Request):
    return _normativas_handler(request)


def _deep_health_cached() -> dict | None:
    """El último resultado de /health/deep si tiene menos de ``_DEEP_HEALTH_TTL`` segundos."""
    cached = _deep_health_cache.get("result")
    if (
        cached
        and _time.monotonic() - _deep_health_cache.get("ts", 0.0) < _DEEP_HEALTH_TTL
    ):
        return cached
    return None


def _groq_catalogue_status(model: str) -> str:
    """Estado de *model* en el catálogo de Groq, con el formato de /health/deep.

    ``ok`` si Groq lo sirve con la clave del servicio, ``error: ModelNotFound`` si responde
    404 (retirado o desconocido) y ``error: CheckInconclusive`` si no se pudo saber (sin red,
    401, 429 o 5xx).
    """
    try:
        available = _check_groq_model(settings.groq_api_key, model)
    except Exception as e:  # _check_groq_model no lanza; esto cubre un cambio futuro
        return f"error: {type(e).__name__}"
    if available is True:
        return "ok"
    if available is False:
        return "error: ModelNotFound"
    return "error: CheckInconclusive"


def _deep_health_check(state) -> dict:
    """Comprueba el índice y los dos modelos. Síncrona y bloqueante (Chroma y httpx): se
    ejecuta en un hilo. No llama a la generación: ``_check_groq_model`` es un
    ``GET /models/{id}``, que no genera texto."""
    result: dict = {
        "chroma": "ok",
        "groq": "ok",
        "groq_fallback": None,
        "groq_model": settings.groq_model,
        "groq_fallback_model": settings.groq_fallback_model or None,
        "groq_model_available_at_startup": state.groq_model_available,
        "corpus_version": state.corpus_version,
    }
    try:
        store.count(state.vectorstore)
    except Exception as e:
        result["chroma"] = f"error: {type(e).__name__}"
    result["groq"] = _groq_catalogue_status(settings.groq_model)
    if settings.groq_fallback_model:
        result["groq_fallback"] = _groq_catalogue_status(settings.groq_fallback_model)
    return result


@app.get("/health/deep")
@limiter.limit(DEEP_HEALTH_RATE_LIMIT)
async def health_deep(request: Request):
    """Estado del índice y de los modelos de Groq, sin generar texto.

    ``groq`` y ``groq_fallback`` dicen si el catálogo de Groq sirve el modelo principal y el
    de respaldo (``groq_fallback`` es nulo si no hay modelo de respaldo). Hasta la 0.5.2
    ``groq`` era el resultado de una generación real; ya no lo es, así que ``ok`` no dice
    que quede cuota para generar: los fallos del modelo principal al generar se cuentan en
    ``legaldev_llm_fallback_total`` (``/metrics``).

    El resultado, también si lleva un error, se reutiliza ``_DEEP_HEALTH_TTL`` segundos. Con
    la caché caducada solo una petición hace la comprobación; las que llegan mientras tanto
    esperan en el cerrojo y devuelven ese mismo resultado.
    """
    cached = _deep_health_cached()
    if cached is not None:
        return cached
    async with request.app.state.deep_health_lock:
        cached = _deep_health_cached()  # lo dejó la petición que tenía el cerrojo
        if cached is not None:
            return cached
        result = await asyncio.to_thread(_deep_health_check, request.app.state)
        _deep_health_cache["result"] = result
        _deep_health_cache["ts"] = _time.monotonic()
        return result


v1 = APIRouter(prefix="/v1", tags=["v1"])


@v1.post("/analyze", response_model=RAGResponse)
@limiter.limit(settings.rate_limit)
async def analyze_v1(
    input: QuestionnaireInput,
    request: Request,
    response: FastAPIResponse,
    _: None = Depends(_verify_api_key),
):
    analysis = await service.analyze(input, request.app.state, via=service.Via.REST)
    response.headers["X-Cache"] = "HIT" if analysis.cache_hit else "MISS"
    return analysis.result.response


@v1.post("/feedback", status_code=201)
@limiter.limit(settings.rate_limit)
def feedback_v1(input: FeedbackInput, request: Request):
    entry = input.model_dump()
    with FEEDBACK_FILE.open("a", encoding="utf-8") as f:
        f.write(_json.dumps(entry) + "\n")
    return {"status": "ok"}


app.include_router(v1)

# Servidor MCP en POST /mcp: solo con MCP_ENABLED y claves (MCP_API_KEYS o API_KEYS; RNF-15).
_mcp_server.mount_if_enabled(app)
