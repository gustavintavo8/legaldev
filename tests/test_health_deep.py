"""``GET /health/deep`` sin generación, con cerrojo, caché y límite (0.5.3).

Hasta la 0.5.2 la ruta hacía una generación real («ping») en Groq, sin clave, sin límite y
sin cerrojo: la caché de 60 s se escribía después de la llamada, así que 30 peticiones a la
vez eran 30 generaciones (revisión del 21/11/2026, elemento 3). Ahora consulta el catálogo
de modelos (``_check_groq_model``, un ``GET /models/{id}`` que no genera texto) para el
modelo principal y el de respaldo, con una sola comprobación en curso.

Aquí ``_check_groq_model`` es un doble que cuenta las llamadas: ninguna prueba sale a la red.
"""

import asyncio
import time
from unittest.mock import patch

import limits
import pytest
from httpx import ASGITransport, AsyncClient

import app.main as main_module
from tests.conftest import _patched_app

PRINCIPAL = "modelo-principal"
RESPALDO = "modelo-de-respaldo"


class CatalogoGroq:
    """Doble de ``_check_groq_model``: apunta cada modelo consultado y devuelve lo que se le
    diga (``True`` por defecto). ``espera`` simula la latencia de la red."""

    def __init__(self, respuestas: dict | None = None, espera: float = 0.0) -> None:
        self.respuestas = respuestas or {}
        self.espera = espera
        self.llamadas: list[str] = []
        self.en_el_bucle: list[bool] = []

    def __call__(self, api_key: str, model: str, timeout: float = 5.0):
        self.llamadas.append(model)
        try:
            asyncio.get_running_loop()
            self.en_el_bucle.append(True)
        except RuntimeError:
            self.en_el_bucle.append(False)
        if self.espera:
            time.sleep(self.espera)
        respuesta = self.respuestas.get(model, True)
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta


@pytest.fixture(autouse=True)
def _modelos_y_cache_limpia():
    with patch.multiple(
        main_module.settings, groq_model=PRINCIPAL, groq_fallback_model=RESPALDO
    ):
        main_module._deep_health_cache.clear()
        yield
        main_module._deep_health_cache.clear()


def _con_catalogo(catalogo: CatalogoGroq):
    return patch.object(main_module, "_check_groq_model", catalogo)


# ----------------------------------------------------------------------- sin generación


def test_deep_health_asks_the_catalogue_and_never_generates(client):
    """Una consulta al catálogo por modelo, y ninguna llamada de generación."""
    catalogo = CatalogoGroq()
    modelo = (
        client.app.state.groq_client
    )  # el mismo doble hace de principal y de respaldo
    modelo.invoke.reset_mock()

    with _con_catalogo(catalogo):
        response = client.get("/health/deep")

    assert response.status_code == 200
    assert catalogo.llamadas == [PRINCIPAL, RESPALDO]
    modelo.invoke.assert_not_called()
    assert response.json() == {
        "chroma": "ok",
        "groq": "ok",
        "groq_fallback": "ok",
        "groq_model": PRINCIPAL,
        "groq_fallback_model": RESPALDO,
        "groq_model_available_at_startup": True,
        "corpus_version": "abc123def456",
    }


def test_deep_health_runs_the_check_off_the_event_loop(client):
    """La consulta a Groq es bloqueante (httpx síncrono, hasta 5 s por modelo): va en un
    hilo, para que la API y /mcp sigan atendiendo mientras dura."""
    catalogo = CatalogoGroq()
    with _con_catalogo(catalogo):
        client.get("/health/deep")
    assert catalogo.en_el_bucle == [False, False]


@pytest.mark.parametrize(
    ("respuesta", "estado"),
    [
        (True, "ok"),
        (False, "error: ModelNotFound"),  # 404: retirado o desconocido
        (None, "error: CheckInconclusive"),  # sin red, 401, 429 o 5xx
        (RuntimeError("inesperado"), "error: RuntimeError"),
    ],
)
def test_deep_health_reports_each_model_on_its_own(client, respuesta, estado):
    """``groq`` es el modelo principal y ``groq_fallback`` el de respaldo; el fallo de uno
    no cambia el estado del otro."""
    with _con_catalogo(CatalogoGroq({PRINCIPAL: respuesta})):
        data = client.get("/health/deep").json()
    assert (data["groq"], data["groq_fallback"]) == (estado, "ok")

    main_module._deep_health_cache.clear()
    with _con_catalogo(CatalogoGroq({RESPALDO: respuesta})):
        data = client.get("/health/deep").json()
    assert (data["groq"], data["groq_fallback"]) == ("ok", estado)


def test_deep_health_without_fallback_model_checks_only_the_main_one(client):
    catalogo = CatalogoGroq()
    with (
        patch.object(main_module.settings, "groq_fallback_model", ""),
        _con_catalogo(catalogo),
    ):
        data = client.get("/health/deep").json()
    assert catalogo.llamadas == [PRINCIPAL]
    assert data["groq"] == "ok"
    assert data["groq_fallback"] is None
    assert data["groq_fallback_model"] is None


# --------------------------------------------------------------------- cerrojo y caché


def test_thirty_simultaneous_requests_run_a_single_check(mock_doc):
    """30 peticiones a la vez: una comprobación (una consulta por modelo y un recuento del
    índice); las otras 29 esperan y reciben ese mismo resultado."""
    catalogo = CatalogoGroq(espera=0.2)

    async def _rafaga():
        with _patched_app(mock_doc) as app, _con_catalogo(catalogo):
            async with app.router.lifespan_context(app):
                # El arranque ya ha consultado el modelo principal y contado el índice.
                catalogo.llamadas.clear()
                recuento = app.state.vectorstore._collection.count
                recuento.reset_mock()
                app.state.groq_client.invoke.reset_mock()
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as http:
                    respuestas = await asyncio.gather(
                        *(http.get("/health/deep") for _ in range(30))
                    )
                return respuestas, recuento.call_count, app.state.groq_client.invoke

    respuestas, recuentos, invoke = asyncio.run(_rafaga())

    assert [r.status_code for r in respuestas] == [200] * 30
    assert catalogo.llamadas == [PRINCIPAL, RESPALDO]
    assert recuentos == 1
    invoke.assert_not_called()
    assert all(r.json() == respuestas[0].json() for r in respuestas)
    assert respuestas[0].json()["groq"] == "ok"


def test_deep_health_is_cached_for_the_ttl(client):
    """Dentro de la ventana no se vuelve a consultar; al caducar, sí (también se guarda un
    resultado con error: un proveedor caído no se sondea más de una vez por ventana)."""
    catalogo = CatalogoGroq({PRINCIPAL: False})
    with _con_catalogo(catalogo):
        primera = client.get("/health/deep").json()
        segunda = client.get("/health/deep").json()
        assert catalogo.llamadas == [PRINCIPAL, RESPALDO]
        assert primera == segunda
        assert primera["groq"] == "error: ModelNotFound"

        catalogo.respuestas[PRINCIPAL] = True
        with patch.object(main_module, "_DEEP_HEALTH_TTL", 0.0):
            tercera = client.get("/health/deep").json()
    assert catalogo.llamadas == [PRINCIPAL, RESPALDO, PRINCIPAL, RESPALDO]
    assert tercera["groq"] == "ok"


# ------------------------------------------------------------------------------- límite


def test_deep_health_is_rate_limited_per_client(client):
    """La ruta es pública y sin clave: lleva su propio cupo por IP, además de la caché."""
    cupo = limits.parse(main_module.DEEP_HEALTH_RATE_LIMIT)
    assert cupo.get_expiry() == 60
    catalogo = CatalogoGroq()
    with _con_catalogo(catalogo):
        codigos = [
            client.get("/health/deep").status_code for _ in range(cupo.amount + 1)
        ]
    assert codigos == [200] * cupo.amount + [429]
    assert catalogo.llamadas == [PRINCIPAL, RESPALDO]


def test_deep_health_limit_does_not_spend_the_analyze_quota(client, sample_input_dict):
    """Contador propio: agotar el cupo de /health/deep no frena /v1/analyze ni /health."""
    cupo = limits.parse(main_module.DEEP_HEALTH_RATE_LIMIT)
    with _con_catalogo(CatalogoGroq()):
        for _ in range(cupo.amount + 1):
            ultimo = client.get("/health/deep")
    assert ultimo.status_code == 429
    assert client.get("/health").status_code == 200
    assert client.post("/v1/analyze", json=sample_input_dict).status_code == 200
