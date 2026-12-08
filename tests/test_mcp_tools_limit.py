"""Cupo por clave para toda llamada ``tools/call`` en /mcp (MCP_TOOLS_RATE_LIMIT; RNF-21).

La especificación pide limitar las invocaciones de herramientas («Servers MUST rate limit
tool invocations», Tools, Security Considerations). Hasta la 0.5.2 solo ``analizar_proyecto``
tenía límite (PP-17 y el tope diario); ``listar_normativas`` y ``consultar_obligaciones`` no
tenían ninguno (revisión del 21/11/2026, elemento 25). Este cupo es amplio, cuenta cualquier
``tools/call`` de la clave con un contador propio y se comprueba antes que los dos límites de
``analizar_proyecto``, que no cambian (tests/test_mcp_security.py y
tests/test_mcp_daily_limit.py).
"""

import logging
from unittest.mock import patch

import limits
import pytest

from app import config, mcp_guard
from app.config import Settings
from tests._mcp import message, rpc
from tests.conftest import MCP_TEST_KEYS

LISTAR = {"name": "listar_normativas", "arguments": {}}
CONSULTAR = {
    "name": "consultar_obligaciones",
    "arguments": {"normativa": "RGPD", "contexto": "cookies"},
}
DESCONOCIDA = {"name": "borrar_todo", "arguments": {}}


def _analizar(cuestionario):
    return {"name": "analizar_proyecto", "arguments": cuestionario}


def _limites(tools: str, rate: str = "100/minute", daily: str = ""):
    """Los dos límites de analizar_proyecto, holgados salvo que la prueba diga otra cosa:
    así el 429 es del cupo de herramientas."""
    return patch.multiple(
        config.settings,
        mcp_tools_rate_limit=tools,
        rate_limit=rate,
        mcp_daily_limit=daily,
    )


def _estrategia(http):
    return http.app.state.limiter._limiter


def _clave(api_key: str = MCP_TEST_KEYS[0]) -> str:
    return mcp_guard.rate_limit_key(api_key, "testclient")


# ------------------------------------------------------------------------------ el cupo


def test_tools_limit_rejects_with_429_and_retry_after(mcp_http):
    """Con «2/minute», la tercera llamada de la clave recibe 429 con Retry-After (lo que
    falta de la ventana), código -32000 y un mensaje que dice qué se ha agotado. Las tres
    son de herramientas que solo leen el índice y que antes no tenían límite."""
    with _limites("2/minute"):
        assert rpc(mcp_http, "tools/call", LISTAR).status_code == 200
        assert rpc(mcp_http, "tools/call", CONSULTAR).status_code == 200
        rechazo = rpc(mcp_http, "tools/call", LISTAR)

    assert rechazo.status_code == 429
    assert 1 <= int(rechazo.headers["retry-after"]) <= 60
    error = message(rechazo)["error"]
    assert error["code"] == -32000
    assert "llamadas a herramientas" in error["message"]
    assert "(2 por minuto)" in error["message"]
    assert message(rechazo)["id"] == 1


@pytest.mark.parametrize(
    "llamada", [LISTAR, CONSULTAR, DESCONOCIDA], ids=lambda c: c["name"]
)
def test_tools_limit_counts_every_tools_call(mcp_http, llamada):
    """Cuenta cualquier tools/call, también el de una herramienta que no existe (que el
    servidor rechaza después con -32602): la guarda decide antes de entregar la petición."""
    with _limites("1/minute"):
        primera = rpc(mcp_http, "tools/call", llamada)
        assert primera.status_code != 429
        assert rpc(mcp_http, "tools/call", LISTAR).status_code == 429


def test_tools_limit_counts_analizar_proyecto_too(mcp_http, sample_input_dict):
    with _limites("1/minute"):
        ok = rpc(mcp_http, "tools/call", _analizar(sample_input_dict))
        assert ok.status_code == 200
        assert rpc(mcp_http, "tools/call", LISTAR).status_code == 429


def test_tools_limit_does_not_count_discovery_or_listing(mcp_http):
    """server/discover y tools/list no son invocaciones de herramientas: no gastan el cupo
    y siguen respondiendo cuando se agota."""
    with _limites("1/minute"):
        for _ in range(3):
            assert rpc(mcp_http, "server/discover").status_code == 200
            assert rpc(mcp_http, "tools/list").status_code == 200
        assert rpc(mcp_http, "tools/call", LISTAR).status_code == 200
        assert rpc(mcp_http, "tools/call", LISTAR).status_code == 429
        assert rpc(mcp_http, "server/discover").status_code == 200
        assert rpc(mcp_http, "tools/list").status_code == 200


def test_legacy_clients_are_counted_too(mcp_http):
    """Un cliente de la era del initialize, sin Mcp-Method ni Mcp-Name, tampoco se libra: el
    método se lee del cuerpo."""
    with _limites("1/minute"):
        assert rpc(mcp_http, "tools/call", LISTAR, modern=False).status_code == 200
        assert rpc(mcp_http, "tools/call", LISTAR, modern=False).status_code == 429


def test_lying_mcp_method_does_not_dodge_the_limit(mcp_http):
    """Decir tools/list en la cabecera no evita el cupo: cuenta el cuerpo. (El SDK rechaza
    después la primera por la incoherencia.)"""
    mentira = {"Mcp-Method": "tools/list"}
    with _limites("1/minute"):
        primera = rpc(mcp_http, "tools/call", LISTAR, headers=mentira)
        assert primera.status_code == 400
        assert rpc(mcp_http, "tools/call", LISTAR, headers=mentira).status_code == 429


# -------------------------------------------------- relación con los límites de analizar


def test_tools_limit_is_checked_before_the_limits_of_analizar_proyecto(
    mcp_http, sample_input_dict
):
    """Una llamada a analizar_proyecto frenada por el cupo de herramientas no gasta ni el
    cupo por minuto (RATE_LIMIT) ni el tope diario."""
    with _limites("1/minute", rate="5/minute", daily="5/day"):
        assert rpc(mcp_http, "tools/call", LISTAR).status_code == 200
        frenada = rpc(mcp_http, "tools/call", _analizar(sample_input_dict))
        assert frenada.status_code == 429
        assert "llamadas a herramientas" in message(frenada)["error"]["message"]

        estrategia = _estrategia(mcp_http)
        (por_minuto,) = limits.parse_many(config.settings.rate_limit)
        assert estrategia.get_window_stats(por_minuto, _clave())[1] == 5
        diario = config.settings.mcp_daily_limit_item
        restantes = estrategia.get_window_stats(
            diario, _clave(), mcp_guard.DAILY_LIMIT_SCOPE
        )[1]
        assert restantes == 5


def test_tools_counter_is_not_shared_with_an_equal_rate_limit(
    mcp_http, sample_input_dict
):
    """MCP_TOOLS_RATE_LIMIT y RATE_LIMIT con el mismo límite: si compartieran contador, cada
    llamada a analizar_proyecto contaría dos veces y la segunda ya se rechazaría."""
    with _limites("3/minute", rate="3/minute"):
        for _ in range(3):
            assert (
                rpc(mcp_http, "tools/call", _analizar(sample_input_dict)).status_code
                == 200
            )
        assert (
            rpc(mcp_http, "tools/call", _analizar(sample_input_dict)).status_code == 429
        )
    assert mcp_guard.TOOLS_LIMIT_SCOPE != mcp_guard.DAILY_LIMIT_SCOPE
    assert mcp_guard.TOOLS_LIMIT_SCOPE in repr(
        vars(mcp_http.app.state.limiter._storage)
    )


def test_the_limits_of_analizar_proyecto_do_not_change(mcp_http, sample_input_dict):
    """Con el cupo de herramientas holgado, analizar_proyecto se sigue frenando por su cupo
    por minuto, y las otras herramientas no lo gastan (PP-17)."""
    with _limites("100/minute", rate="1/minute"):
        assert (
            rpc(mcp_http, "tools/call", _analizar(sample_input_dict)).status_code == 200
        )
        frenada = rpc(mcp_http, "tools/call", _analizar(sample_input_dict))
        assert frenada.status_code == 429
        assert "llamadas a herramientas" not in message(frenada)["error"]["message"]
        assert rpc(mcp_http, "tools/call", LISTAR).status_code == 200
        assert rpc(mcp_http, "tools/call", CONSULTAR).status_code == 200


# ----------------------------------------------------------------- aislamiento entre claves


def test_tools_limit_is_counted_per_key(mcp_http):
    """Agotar el cupo de una clave no afecta a otra, aunque lleguen desde la misma IP."""
    primera, segunda = MCP_TEST_KEYS

    def llamar(key: str) -> int:
        return rpc(mcp_http, "tools/call", LISTAR, key=key).status_code

    with _limites("1/minute"):
        assert llamar(primera) == 200
        assert llamar(primera) == 429
        assert llamar(segunda) == 200
        assert llamar(segunda) == 429


def test_tools_counter_stores_a_digest_not_the_key(mcp_http):
    with _limites("1/minute"):
        rpc(mcp_http, "tools/call", LISTAR)
    almacen = repr(vars(mcp_http.app.state.limiter._storage))
    assert mcp_guard.TOOLS_LIMIT_SCOPE in almacen
    assert all(k not in almacen for k in MCP_TEST_KEYS)


def test_tools_rejection_is_logged_with_its_own_reason(mcp_http, caplog):
    caplog.set_level(logging.INFO, logger="app.mcp_guard")
    with _limites("1/minute"):
        for _ in range(2):
            rpc(mcp_http, "tools/call", LISTAR)
    assert '"reason": "ToolsRateLimited"' in caplog.text
    assert '"status": 429' in caplog.text


# ------------------------------------------------------------- valor por defecto y ausencia


def test_default_is_sixty_calls_per_minute(mcp_http, monkeypatch):
    """El valor por defecto, sin la variable ni .env: 60 por minuto. Y con él, la llamada 61
    de la clave en un minuto recibe 429."""
    monkeypatch.delenv("MCP_TOOLS_RATE_LIMIT", raising=False)
    por_defecto = Settings(groq_api_key="x", _env_file=None)
    assert por_defecto.mcp_tools_rate_limit == "60/minute"
    (item,) = por_defecto.mcp_tools_rate_limit_items
    assert (item.amount, item.get_expiry()) == (60, 60)

    with _limites("60/minute"):
        codigos = [rpc(mcp_http, "tools/call", LISTAR).status_code for _ in range(61)]
    assert codigos == [200] * 60 + [429]


@pytest.mark.parametrize("valor", ["", "0", "0/minute", "  "])
def test_no_tools_limit_when_empty_or_zero(valor):
    s = Settings(groq_api_key="x", mcp_tools_rate_limit=valor)
    assert s.mcp_tools_rate_limit == ""
    assert s.mcp_tools_rate_limit_items == []


def test_without_tools_limit_nothing_is_counted(mcp_http):
    with _limites(""):
        for _ in range(5):
            assert rpc(mcp_http, "tools/call", LISTAR).status_code == 200
    almacen = repr(vars(mcp_http.app.state.limiter._storage))
    assert mcp_guard.TOOLS_LIMIT_SCOPE not in almacen


def test_tools_limit_accepts_several_windows(mcp_http):
    """Como RATE_LIMIT, admite varios límites; basta con que se agote uno."""
    s = Settings(groq_api_key="x", mcp_tools_rate_limit=" 60/minute;1000/day ")
    assert s.mcp_tools_rate_limit == "60/minute;1000/day"
    assert [i.amount for i in s.mcp_tools_rate_limit_items] == [60, 1000]

    with _limites("100/minute;1/day"):
        assert rpc(mcp_http, "tools/call", LISTAR).status_code == 200
        rechazo = rpc(mcp_http, "tools/call", LISTAR)
    assert rechazo.status_code == 429
    assert int(rechazo.headers["retry-after"]) > 3600


@pytest.mark.parametrize(
    "valor", ["60", "sesenta", "-1/minute", "60/minute;0/day", "60/fortnight"]
)
def test_tools_limit_rejects_what_it_cannot_read(valor):
    """Falla al arrancar, como MCP_DAILY_LIMIT: un valor que no es un cupo no se interpreta
    a medias. «60» sin unidad no dice por cuánto tiempo."""
    with pytest.raises(ValueError, match="MCP_TOOLS_RATE_LIMIT"):
        Settings(groq_api_key="x", mcp_tools_rate_limit=valor)
