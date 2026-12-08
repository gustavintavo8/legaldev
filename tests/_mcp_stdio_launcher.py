"""Proceso hijo de tests/test_mcp_stdio.py: ``app.mcp_stdio`` con el motor simulado.

Los ``patch`` de una prueba no cruzan el límite del proceso, así que se aplican aquí, con la
misma lista que ``tests/conftest.py`` (índice, embeddings, reordenador y Groq simulados; sin
red ni disco). Importar ``tests.conftest`` fija además las variables de entorno de las
pruebas antes de que se importe ``app``. La prueba lo lanza con un directorio de trabajo sin
``.env`` y ``PYTHONPATH`` apuntando al repositorio.

Los embeddings simulados escriben en stdout al construirse, como hacen algunas bibliotecas al
cargar: la prueba comprueba que eso acaba en stderr y no corrompe el protocolo.

El hijo arranca con los tres límites de ``/mcp`` a una llamada (``LIMITES_A_UNO``): por stdio
no hay guarda, así que la sesión de la prueba, que hace cinco ``tools/call``, tiene que
funcionar igual.
"""

import os
from unittest.mock import MagicMock, patch

from tests.conftest import _patched_app, fake_rerank, make_mock_doc

RUIDO_STDOUT = "ruido de la carga escrito en stdout"
LIMITES_A_UNO = {
    "MCP_TOOLS_RATE_LIMIT": "1/minute",
    "RATE_LIMIT": "1/minute",
    "MCP_DAILY_LIMIT": "1/day",
}


def _embeddings_ruidosos(*args, **kwargs):
    print(RUIDO_STDOUT, flush=True)
    return MagicMock()


def main() -> None:
    # Después de importar tests.conftest (que fija el entorno de las pruebas) y antes de
    # importar app: Settings lee el entorno al importarse.
    os.environ.update(LIMITES_A_UNO)
    with (
        _patched_app(make_mock_doc()),
        patch("app.main.HuggingFaceEmbeddings", side_effect=_embeddings_ruidosos),
        patch("app.reranker.rerank", side_effect=fake_rerank),
    ):
        from app import mcp_stdio

        mcp_stdio.main()


if __name__ == "__main__":
    main()
