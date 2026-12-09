"""Proxy local mínimo que añade ``X-API-Key`` a cada petición y la reenvía a otro servidor.

Existe para herramientas que no dejan añadir cabeceras, como la batería de conformidad de
MCP (``npx @modelcontextprotocol/conformance``, ``docs/mcp/conformidad/``). ``/mcp`` exige
``X-API-Key`` y esa herramienta solo recibe una URL.

Qué hace:

* Escucha solo en 127.0.0.1.
* Reenvía cualquier método (también GET y DELETE, que ``/mcp`` responde con 405) con la ruta,
  la consulta, el cuerpo y las cabeceras de la petición tal como llegan. ``Host`` y ``Origin``
  no se tocan, para que lo que se pruebe sea el servidor y no el proxy.
* Añade ``X-API-Key`` con el valor de ``LEGALDEV_API_KEY`` (no se imprime ni se guarda). Si
  la petición ya trae esa cabecera, la sustituye.
* Devuelve el código, las cabeceras y el cuerpo del servidor sin cambios y sin esperar a que
  termine: las respuestas de ``/mcp`` son flujos SSE.

Uso, con el servidor de ``tools/servidor_mcp_prueba.py`` en el puerto 8766:

    LEGALDEV_API_KEY=<clave de prueba> uv run python tools/proxy_clave_mcp.py \\
        --destino http://127.0.0.1:8766 --puerto 8767

y la herramienta se apunta a ``http://127.0.0.1:8767/mcp``.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import sys

import httpx
from starlette.applications import Starlette
from starlette.background import BackgroundTask
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response, StreamingResponse
from starlette.routing import Route

# Cabeceras de un solo salto: no se reenvían en ningún sentido.
SALTO = frozenset(
    {
        "connection",
        "keep-alive",
        "proxy-connection",
        "transfer-encoding",
        "te",
        "trailer",
        "upgrade",
    }
)
METODOS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"]


def cabeceras_salida(
    entrada: list[tuple[str, str]], clave: str
) -> list[tuple[str, str]]:
    """Las cabeceras de la petición sin las de un salto ni ``X-API-Key``, más la clave."""
    fuera = SALTO | {"x-api-key", "content-length"}
    salida = [(k, v) for k, v in entrada if k.lower() not in fuera]
    salida.append(("x-api-key", clave))
    return salida


def crear_app(
    destino: str, clave: str, transporte: httpx.AsyncBaseTransport | None = None
) -> Starlette:
    """El proxy. ``transporte`` solo lo usan las pruebas, para no abrir sockets."""
    cliente = httpx.AsyncClient(base_url=destino, timeout=None, transport=transporte)

    async def reenviar(request: Request) -> Response:
        cuerpo = await request.body()
        peticion = cliente.build_request(
            request.method,
            httpx.URL(path=request.url.path, query=request.url.query.encode()),
            headers=cabeceras_salida(request.headers.items(), clave),
            content=cuerpo,
        )
        try:
            respuesta = await cliente.send(peticion, stream=True)
        except httpx.TransportError as exc:
            return PlainTextResponse(f"Destino no disponible: {exc}", status_code=502)
        # date y server los pone también el uvicorn del proxy: se quitan para no duplicarlos.
        cabeceras = [
            (k, v)
            for k, v in respuesta.headers.multi_items()
            if k.lower() not in SALTO | {"date", "server"}
        ]
        return StreamingResponse(
            respuesta.aiter_raw(),
            status_code=respuesta.status_code,
            headers=dict(cabeceras),
            background=BackgroundTask(respuesta.aclose),
        )

    @contextlib.asynccontextmanager
    async def ciclo(_app):
        try:
            yield
        finally:
            await cliente.aclose()

    return Starlette(
        routes=[Route("/{ruta:path}", reenviar, methods=METODOS)],
        lifespan=ciclo,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--destino", default="http://127.0.0.1:8766")
    ap.add_argument("--puerto", type=int, default=8767)
    args = ap.parse_args(argv)

    clave = os.environ.get("LEGALDEV_API_KEY", "").strip()
    if not clave:
        print("Falta LEGALDEV_API_KEY (la clave de prueba de /mcp).", file=sys.stderr)
        return 2

    import uvicorn

    uvicorn.run(
        crear_app(args.destino, clave),
        host="127.0.0.1",
        port=args.puerto,
        log_level="warning",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
