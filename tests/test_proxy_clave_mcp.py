"""Proxy que añade X-API-Key (tools/proxy_clave_mcp.py; docs/mcp/conformidad).

Sin red: el destino es un ``httpx.MockTransport`` que devuelve lo que recibió.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

from tools import proxy_clave_mcp as proxy  # noqa: E402

CLAVE = "clave-del-proxy"


def _eco(request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        405 if request.method == "GET" else 200,
        headers={"content-type": "text/event-stream", "mcp-prueba": "si"},
        stream=httpx.ByteStream(
            json.dumps(
                {
                    "metodo": request.method,
                    "ruta": request.url.raw_path.decode(),
                    "cabeceras": dict(request.headers),
                    "cuerpo": request.content.decode(),
                }
            ).encode()
        ),
    )


def _cliente() -> TestClient:
    app = proxy.crear_app("http://destino", CLAVE, transporte=httpx.MockTransport(_eco))
    return TestClient(app, base_url="http://127.0.0.1:8767")


def test_anade_la_clave_y_conserva_host_origin_y_cuerpo():
    with _cliente() as c:
        r = c.post(
            "/mcp?x=1",
            content=b'{"jsonrpc":"2.0"}',
            headers={
                "Origin": "http://evil.example.com",
                "Content-Type": "application/json",
            },
        )
    eco = json.loads(r.content)
    assert r.status_code == 200
    assert r.headers["mcp-prueba"] == "si"
    assert r.headers["content-type"] == "text/event-stream"
    assert eco["ruta"] == "/mcp?x=1"
    assert eco["cuerpo"] == '{"jsonrpc":"2.0"}'
    assert eco["cabeceras"]["x-api-key"] == CLAVE
    assert eco["cabeceras"]["origin"] == "http://evil.example.com"
    assert eco["cabeceras"]["host"] == "127.0.0.1:8767"


def test_sustituye_la_clave_que_traiga_la_peticion():
    with _cliente() as c:
        r = c.post("/mcp", headers={"X-API-Key": "otra"})
    assert json.loads(r.content)["cabeceras"]["x-api-key"] == CLAVE


def test_reenvia_get_y_su_codigo():
    with _cliente() as c:
        r = c.get("/mcp")
    assert r.status_code == 405
    assert json.loads(r.content)["metodo"] == "GET"


def test_destino_caido_es_502():
    def _caido(request):
        raise httpx.ConnectError("sin conexión", request=request)

    app = proxy.crear_app(
        "http://destino", CLAVE, transporte=httpx.MockTransport(_caido)
    )
    with TestClient(app) as c:
        r = c.post("/mcp")
    assert r.status_code == 502
    assert CLAVE not in r.text


def test_sin_clave_no_arranca(monkeypatch, capsys):
    monkeypatch.delenv("LEGALDEV_API_KEY", raising=False)
    assert proxy.main([]) == 2
    assert "LEGALDEV_API_KEY" in capsys.readouterr().err
