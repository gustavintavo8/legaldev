# ¿Es reproducible el índice? (09/12/2026)

`tools/verify_index.py` (`make verify-index`) vuelve a trocear los PDF del corpus con el
segmentador actual y compara el resultado con lo guardado en `chroma_db`. No calcula
embeddings ni reindexa.

## Qué compara

- La versión del corpus de `.corpus_version` con la que sale de los PDF (`_compute_corpus_version`,
  un hash del nombre y el tamaño de cada PDF).
- El `splitter_version` de `.index_meta.json` con `SPLITTER_VERSION` de `app/ingest.py`.
- Documento a documento: el número de fragmentos y una huella de sus textos. La huella es el
  SHA-256 de la lista ordenada de los SHA-256 de cada fragmento, así que no depende del orden
  en que Chroma los devuelve.

No compara los metadatos de cada fragmento (página, artículo) ni los embeddings.

El troceo repite el bucle de `ingest.main`: página a página con `_load_pages`, `doc_type`
puesto antes de `split_document` y el filtro de `_is_meaningful`. Si ese bucle cambia, hay
que cambiar también `fragmentos_actuales`.

## Cómo abre el índice

Siempre sobre una copia en el directorio temporal, porque Chroma abre la base en escritura y
abrir el original lo modifica. La copia se lee en un proceso hijo que solo importa `chromadb`.
En Windows, Chroma deja abiertos los ficheros del índice HNSW hasta que termina el proceso, y
desde el mismo proceso la copia no se podía borrar (WinError 32 en `data_level0.bin`). Al
acabar, o si algo falla, la copia se borra.

## Resultado del 09/12/2026

Orden, desde la raíz del repositorio (`app/` igual que en la etiqueta `v0.5.3`, y
`tools/verify_index.py` de la rama `feat/mcp-server`):

```
uv run python tools/verify_index.py --docs <carpeta con los 22 PDF> --chroma chroma_db
```

Los PDF no están en git. Se usaron los 22 de la copia de trabajo principal, y sus SHA-256
coinciden los 22 con la tabla de `docs/CORPUS_SOURCES.md`.

- Versión del corpus: `7a2029a4dfd8` en el índice y en los PDF.
- Versión del segmentador: 2 en el índice y en el código.
- 22 documentos y 13.756 fragmentos en el índice y al volver a trocear. Los 22 tienen el
  mismo número de fragmentos y la misma huella.
- Salida 0: el índice guardado (creado el 12/09/2026) es reproducible con el segmentador
  actual.
- Tardó 53 s en el portátil de desarrollo. `chroma_db/chroma.sqlite3` quedó igual byte a
  byte (mismo SHA-256 antes y después) y la copia temporal desapareció.

Salida completa en `verificacion-2026-12-09.txt`.

## Pruebas

`tests/test_verify_index.py`, sobre un índice de Chroma de mentira en un directorio temporal,
con embeddings fijos y un cargador de páginas falso (sin PDF ni modelo): índice igual (salida
0, original intacto y copia borrada), un fragmento de más, el mismo número con otro texto, un
documento que falta en cada lado, otra versión del segmentador, la copia se borra aunque falle
la lectura, y sin índice o sin PDF la salida es 2.
