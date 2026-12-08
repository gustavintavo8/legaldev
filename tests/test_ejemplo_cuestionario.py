"""El cuestionario de ejemplo de la documentación (``docs/ejemplo-cuestionario.json``).

Es el cuerpo que envían el curl del README y el del Manual de usuario de la memoria del TFG
(``-d @docs/ejemplo-cuestionario.json``), para que nadie tenga que copiar el JSON de un PDF.
Estas pruebas fallan si deja de ser un cuerpo válido de ``POST /v1/analyze``: un campo nuevo
en ``QuestionnaireInput``, un valor que sale de una enumeración, un fichero que no es JSON
(una cadena partida en varias líneas, por ejemplo) o que lleva BOM, que curl enviaría.
"""

import json
from pathlib import Path

from app.models import QuestionnaireInput

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLO = RAIZ / "docs" / "ejemplo-cuestionario.json"
ORDEN_CURL = "-d @docs/ejemplo-cuestionario.json"


def _como_lo_envia_curl(crudo: bytes) -> bytes:
    """``curl -d @fichero`` quita los saltos de línea y los retornos de carro del fichero
    antes de enviarlo (``--data-binary`` no; el README y el manual usan ``-d``).

    En un JSON válido eso no cambia nada: un salto de línea sin escapar solo puede estar
    entre dos elementos, donde es espacio en blanco, nunca dentro de una cadena. El defecto
    del listado del manual (la descripción partida en cuatro líneas al copiarla del PDF) no
    era de curl: ese texto ya no era JSON, y aquí lo detectaría la primera prueba al leer el
    fichero. Por eso no hay una prueba que compare el JSON antes y después de curl: no
    podría fallar (revisión de la 0.5.3)."""
    return crudo.replace(b"\r", b"").replace(b"\n", b"")


def test_el_ejemplo_es_un_objeto_json_en_utf8_sin_bom():
    crudo = EJEMPLO.read_bytes()
    assert not crudo.startswith(b"\xef\xbb\xbf"), (
        "curl envía el fichero tal cual, BOM incluido"
    )
    datos = json.loads(crudo.decode("utf-8"))
    assert isinstance(datos, dict)


def test_el_ejemplo_trae_exactamente_los_campos_del_modelo():
    """Los 16, sin faltar ni sobrar: los que tienen valor por defecto también, para que el
    ejemplo enseñe el cuestionario completo. Si el modelo gana o pierde un campo, falla."""
    datos = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    assert set(datos) == set(QuestionnaireInput.model_fields)
    assert len(datos) == 16


def test_el_ejemplo_valida_contra_el_modelo_de_entrada_sin_conversiones():
    """Valida tal cual: lo que el modelo devuelve es lo mismo que hay en el fichero, sin que
    pydantic haya tenido que convertir nada («true» por true, un número por una cadena)."""
    datos = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    modelo = QuestionnaireInput.model_validate_json(EJEMPLO.read_bytes())
    assert modelo.model_dump(mode="json") == datos


def test_post_v1_analyze_acepta_el_ejemplo_como_lo_envia_curl(client):
    respuesta = client.post(
        "/v1/analyze",
        content=_como_lo_envia_curl(EJEMPLO.read_bytes()),
        headers={"Content-Type": "application/json"},
    )
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["respuesta_completa"]


def test_el_readme_envia_el_ejemplo_con_curl():
    """El README remite al fichero con la orden que se puede copiar; si el fichero cambia de
    sitio, esta prueba obliga a cambiar también la orden."""
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert ORDEN_CURL in readme
    assert EJEMPLO.relative_to(RAIZ).as_posix() == ORDEN_CURL.removeprefix("-d @")
