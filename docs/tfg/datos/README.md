# Datos de la memoria del TFG

Copia de la carpeta `datos/` del repositorio de la memoria del TFG (`legaldev-tfg`), en su
commit `d41d44d` (9 de diciembre de 2026). Se copió el 9 de diciembre de 2026 con
`git show d41d44d:datos/<fichero>`, es decir, lo confirmado en ese commit y no la copia de
trabajo. Cada fichero es igual byte a byte al del repositorio de la memoria: tiene el mismo
identificador de objeto de git (comprobado con `git hash-object`). El `.gitattributes` de
esta carpeta desactiva la conversión de finales de línea para que siga siéndolo.

Son las salidas reales que cita la memoria. Varias se capturaron con PowerShell: algunos
ficheros empiezan por la marca de orden de bytes (BOM), y en `normativas.json` y
`openapi.json` las tildes salen mal decodificadas («AdecuaciÃ³n»). Se dejan como están.

## Qué es cada fichero

Salvo que se diga otra cosa, son del 18 de septiembre de 2026, con LegalDev en
`main@9f173ce` (versión 0.4.0). En el repositorio de la memoria, las capturas llegaron en
el commit `237a920` y lo derivado de ellas (`md2tex.py` y lo que genera), en `998a2f4`,
el mismo día. Solo `cifras.tex` ha cambiado después.

| Fichero | Qué es | De dónde sale |
|---|---|---|
| `cifras.tex` | Macros de LaTeX con todas las cifras que comparten los capítulos de la memoria. Es la única fuente de las cifras. | Se escribe a mano. Cada grupo de macros dice en un comentario de qué medición o de qué fichero sale. Es la versión de `d41d44d`, con las cifras de la 0.5.3. |
| `eval_13casos.txt` | Salida de la batería de regresión de la recuperación (13 casos). Lleva al principio el aviso de PowerShell por lo que el script escribe en stderr. | `python tools/eval_retrieval.py` (lo dice su primera línea). |
| `eval_13casos.csv` | La misma batería en una tabla: caso, estado, *recall*, falsos positivos, fragmentos, fuentes y problemas. | `python datos/md2tex.py` a partir de `eval_13casos.txt`. |
| `health_deep.json` | Respuesta de `GET /health/deep` del servicio en producción. | Petición al Space. |
| `informe_ejemplo_entrada.json` | Cuestionario del informe de ejemplo (un SaaS para autónomos con IA generativa). | Es el cuerpo de la petición cuya respuesta es `informe_ejemplo.json`. |
| `informe_ejemplo.json` | Respuesta de `POST /v1/analyze` del servicio en producción a ese cuestionario. | Petición al Space. |
| `informe_ejemplo_meta.txt` | Estado HTTP, tiempo (22.696 ms), `X-Cache` y `X-Request-ID` de esa petición. | Petición al Space. |
| `informe_ejemplo.md` | El informe de `informe_ejemplo.json` en Markdown. | `python datos/md2tex.py`. |
| `informe_ejemplo.tex` | El mismo informe en LaTeX, para el anexo de la memoria. | `python datos/md2tex.py`. |
| `md2tex.py` | Script que genera `informe_ejemplo.md`, `informe_ejemplo.tex` y `eval_13casos.csv`. | Se ejecuta desde la raíz del repositorio de la memoria. |
| `metadato_articulo.txt` | Cuántos fragmentos del índice llevan el metadato de artículo, por documento (1.422 de 13.756, el 10,3 %). Medido el 25 de septiembre de 2026 y confirmado en `cf5f3d9` el 26. | Consulta de solo lectura a `chroma_db/chroma.sqlite3` (lo dice su cabecera). |
| `normativas.json` | Respuesta de `GET /normativas` del servicio en producción: los 22 documentos del índice. | Petición al Space. |
| `openapi.json` | Esquema OpenAPI del servicio en producción (versión 0.4.0). | `GET /openapi.json` del Space. |
| `pytest.txt` | Suite rápida: 295 pruebas pasan y 1 deseleccionada, en 15,6 s. | `pytest -m 'not slow' -q` (lo dice su primera línea). |
| `urls_bib_check.txt` | Estado HTTP de cada URL de la bibliografía. | Comprobación del repositorio de la memoria. El fichero no dice la orden. Llegó en el commit `998a2f4` (18 de septiembre de 2026) y no ha cambiado. |

## Lo que se dejó fuera

- `datos/extra/`, que no entraba en esta copia: son las cifras de cada capítulo, que
  carga `cifras.tex`.
- `pytest_cov.txt` y `pytest_slow.txt` (26 de septiembre de 2026, la suite con cobertura y
  la prueba lenta). No llevan claves, correos, teléfonos ni direcciones IP, pero sí la ruta
  de la carpeta del usuario en el portátil de desarrollo (`C:\Users\<usuario>\…`), que este
  repositorio no publica en ningún otro sitio. Se quedan en el repositorio de la memoria.

## Búsqueda de secretos y datos personales

Antes de copiar se buscaron en el contenido confirmado de cada fichero claves de Groq
(`gsk_`) y de Hugging Face (`hf_`), asignaciones de claves, contraseñas y tokens, correos,
teléfonos, direcciones IP y rutas de usuario. Lo único que apareció, aparte de las dos
rutas de arriba:

- En `cifras.tex`, una cadena con forma de correo que es LaTeX y no un correo, y la
  dirección del Space de Hugging Face, que ya está en el `README.md` de este repositorio.
- En `urls_bib_check.txt`, la URL del Space, también publicada ya.
- En `openapi.json`, el nombre de la cabecera `X-API-Key`, sin ningún valor.

Total copiado: 15 ficheros y 104.208 bytes.
