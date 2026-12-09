"""Comprueba si el índice de Chroma se puede reproducir con el segmentador actual.

Vuelve a trocear los PDF del corpus igual que ``app/ingest.py`` (sin calcular embeddings) y
compara, documento a documento, con lo guardado en el índice:

* el número de fragmentos;
* una huella de sus textos: SHA-256 de la lista ordenada de los SHA-256 de cada fragmento.
  No depende del orden, porque Chroma no devuelve los fragmentos en el orden de inserción.

Antes compara la versión del corpus (``.corpus_version``) con la que sale de los PDF y el
``splitter_version`` de ``.index_meta.json`` con ``SPLITTER_VERSION``.

El índice se abre siempre en una COPIA temporal: Chroma abre la base en escritura y abrir el
original lo modifica. La copia se borra al acabar, también si algo falla. No se toca
``app/ingest.py`` ni el índice.

El bucle de troceo repite el de ``ingest.main`` (página a página, con ``doc_type`` puesto antes
de trocear y el filtro de ``_is_meaningful``). Si ``ingest.main`` cambia, hay que cambiar
también ``fragmentos_actuales``.

Uso, desde la raíz del repositorio:

    uv run python tools/verify_index.py [--docs ./docs] [--chroma ./chroma_db]

Sale con 0 si todo coincide, con 1 si hay alguna diferencia y con 2 si falta algo.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app import ingest  # noqa: E402
from app.legal_splitter import split_document  # noqa: E402

LOTE = 2000


def huella(textos: Iterable[str]) -> str:
    """SHA-256 de la lista ordenada de los SHA-256 de cada texto (no depende del orden)."""
    trozos = sorted(hashlib.sha256(t.encode("utf-8")).hexdigest() for t in textos)
    return hashlib.sha256("\n".join(trozos).encode("ascii")).hexdigest()


def fragmentos_actuales(
    docs_dir: Path, cargar: Callable[[Path], list] | None = None
) -> dict[str, list[str]]:
    """Los textos de los fragmentos que produciría hoy la ingesta, por documento."""
    cargar = cargar or ingest._load_pages
    resultado: dict[str, list[str]] = {}
    for pdf_path in sorted(docs_dir.glob("*.pdf")):
        doc_type = ingest.get_doc_type(pdf_path.name)
        textos: list[str] = []
        for page in cargar(pdf_path):
            page.metadata["doc_type"] = doc_type
            for chunk in split_document(page):
                if ingest._is_meaningful(chunk):
                    textos.append(chunk.page_content)
        resultado[pdf_path.name] = textos
    return resultado


def _borrar(directorio: Path, intentos: int = 5) -> None:
    for i in range(intentos):
        try:
            shutil.rmtree(directorio)
            return
        except FileNotFoundError:
            return
        except OSError:
            if i == intentos - 1:
                raise
            time.sleep(0.5 * (i + 1))


# Lo que ejecuta el proceso hijo (``python -c``): solo importa chromadb, no la aplicación.
# Argumentos: copia del índice, fichero JSON de salida, nombre de la colección y tamaño de lote.
CODIGO_HIJO = """
import json, sys
import chromadb
copia, destino, nombre, lote = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
coleccion = chromadb.PersistentClient(path=copia).get_collection(nombre, embedding_function=None)
resultado = {}
for desde in range(0, coleccion.count(), lote):
    datos = coleccion.get(include=["documents", "metadatas"], limit=lote, offset=desde)
    for texto, meta in zip(datos["documents"], datos["metadatas"], strict=True):
        resultado.setdefault((meta or {}).get("source", "<sin source>"), []).append(texto or "")
with open(destino, "w", encoding="utf-8") as f:
    json.dump(resultado, f, ensure_ascii=False)
"""


def fragmentos_indice(chroma_dir: Path) -> dict[str, list[str]]:
    """Los textos guardados en el índice, por ``source``, leídos de una copia temporal.

    La copia se lee en un proceso hijo. En Windows, Chroma deja abiertos los ficheros del
    índice HNSW hasta que termina el proceso, y la copia no se podría borrar desde este.
    """
    copia_raiz = Path(tempfile.mkdtemp(prefix="verify-index-"))
    try:
        copia = copia_raiz / "chroma_db"
        shutil.copytree(chroma_dir, copia)
        destino = copia_raiz / "fragmentos.json"
        hijo = subprocess.run(
            [sys.executable, "-c", CODIGO_HIJO, str(copia), str(destino)]
            + [ingest.COLLECTION_NAME, str(LOTE)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if hijo.returncode != 0:
            raise RuntimeError(
                f"No se pudo leer la copia del índice:\n{hijo.stderr[-2000:]}"
            )
        return json.loads(destino.read_text(encoding="utf-8"))
    finally:
        _borrar(copia_raiz)


@dataclass
class Fila:
    documento: str
    en_indice: int | None
    ahora: int | None
    misma_huella: bool

    @property
    def igual(self) -> bool:
        return self.en_indice == self.ahora and self.misma_huella


def comparar(
    indice: dict[str, list[str]], actuales: dict[str, list[str]]
) -> list[Fila]:
    filas = []
    for doc in sorted(set(indice) | set(actuales)):
        a, b = indice.get(doc), actuales.get(doc)
        filas.append(
            Fila(
                documento=doc,
                en_indice=len(a) if a is not None else None,
                ahora=len(b) if b is not None else None,
                misma_huella=a is not None and b is not None and huella(a) == huella(b),
            )
        )
    return filas


def _leer_meta(chroma_dir: Path) -> tuple[str | None, dict]:
    version = chroma_dir / ".corpus_version"
    meta = chroma_dir / ".index_meta.json"
    return (
        version.read_text(encoding="utf-8").strip() if version.exists() else None,
        json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {},
    )


def verificar(
    docs_dir: Path,
    chroma_dir: Path,
    cargar: Callable[[Path], list] | None = None,
    salida=None,
) -> int:
    salida = salida or sys.stdout

    def escribir(texto: str = "") -> None:
        print(texto, file=salida)

    if not chroma_dir.is_dir() or not any(docs_dir.glob("*.pdf")):
        escribir(f"Falta el índice ({chroma_dir}) o los PDF ({docs_dir}).")
        return 2

    corpus_guardado, meta = _leer_meta(chroma_dir)
    corpus_ahora = ingest._compute_corpus_version(docs_dir)
    splitter_guardado = meta.get("splitter_version")
    cabecera_igual = (
        corpus_guardado == corpus_ahora and splitter_guardado == ingest.SPLITTER_VERSION
    )
    escribir(f"Versión del corpus: índice {corpus_guardado}, PDF {corpus_ahora}")
    escribir(
        f"Versión del segmentador: índice {splitter_guardado}, "
        f"código {ingest.SPLITTER_VERSION}"
    )
    escribir(
        f"Fragmentos según .index_meta.json: {meta.get('chunks')} "
        f"(creado {meta.get('created_at')})"
    )

    filas = comparar(
        fragmentos_indice(chroma_dir), fragmentos_actuales(docs_dir, cargar)
    )

    def num(n: int | None) -> str:
        return "falta" if n is None else str(n)

    escribir()
    escribir("| Documento | En el índice | Ahora | Misma huella |")
    escribir("|---|---:|---:|---|")
    for f in filas:
        escribir(
            f"| {f.documento} | {num(f.en_indice)} | {num(f.ahora)} | "
            f"{'sí' if f.misma_huella else 'no'} |"
        )
    distintas = [f for f in filas if not f.igual]
    total_indice = sum(f.en_indice or 0 for f in filas)
    total_ahora = sum(f.ahora or 0 for f in filas)
    escribir()
    escribir(
        f"Documentos: {len(filas)}. Fragmentos: {total_indice} en el índice y "
        f"{total_ahora} ahora. Documentos distintos: {len(distintas)}."
    )
    igual = cabecera_igual and not distintas
    escribir(
        "Resultado: el índice es reproducible con el segmentador actual."
        if igual
        else "Resultado: el índice NO coincide con lo que produce el segmentador actual."
    )
    return 0 if igual else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--docs", default=os.getenv("DOCS_PATH", "./docs"))
    ap.add_argument("--chroma", default=os.getenv("CHROMA_DB_PATH", "./chroma_db"))
    args = ap.parse_args(argv)
    return verificar(Path(args.docs), Path(args.chroma))


if __name__ == "__main__":
    raise SystemExit(main())
