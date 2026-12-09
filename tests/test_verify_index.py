"""Comprobación de que el índice es reproducible (tools/verify_index.py).

Sobre un índice de Chroma pequeño de mentira en ``tmp_path``, con embeddings fijos (sin
modelo) y un cargador de páginas falso (sin PDF reales). Nunca se abre el índice real.
"""

from __future__ import annotations

import hashlib
import io
import sys
from pathlib import Path

import pytest
from langchain_core.documents import Document

sys.path.insert(0, str(Path(__file__).parent.parent))

from tools import verify_index as vi  # noqa: E402

# Dos documentos, una página cada uno. Los textos son largos para pasar _is_meaningful.
PAGINAS = {
    "A.pdf": "Primer documento de prueba con texto suficiente para ser un fragmento.",
    "B.pdf": "Segundo documento de prueba, también con texto de sobra para el filtro.",
}


def _cargar(pdf_path: Path) -> list[Document]:
    return [
        Document(
            page_content=PAGINAS[pdf_path.name],
            metadata={"source": pdf_path.name, "page": 0, "total_pages": 1},
        )
    ]


def _docs(tmp_path: Path) -> Path:
    docs = tmp_path / "docs"
    docs.mkdir()
    for nombre in PAGINAS:
        (docs / nombre).write_bytes(b"%PDF-falso " + nombre.encode())
    return docs


def _indice(tmp_path: Path, docs: Path, fragmentos: dict[str, list[str]]) -> Path:
    """Índice de mentira con ``fragmentos`` por documento y metadatos al día."""
    import chromadb

    from app import ingest

    destino = tmp_path / "chroma_db"
    cliente = chromadb.PersistentClient(path=str(destino))
    col = cliente.create_collection(ingest.COLLECTION_NAME, embedding_function=None)
    ids, textos, metas = [], [], []
    for fuente, lista in fragmentos.items():
        for i, t in enumerate(lista):
            ids.append(f"{fuente}-{i}")
            textos.append(t)
            metas.append({"source": fuente, "page": 0})
    if ids:
        col.add(
            ids=ids,
            documents=textos,
            metadatas=metas,
            embeddings=[[0.1, 0.2, 0.3]] * len(ids),
        )
    col = cliente = None
    ingest._release_chroma_handles(None)
    (destino / ".corpus_version").write_text(ingest._compute_corpus_version(docs))
    ingest._write_index_meta(
        destino,
        corpus_version=ingest._compute_corpus_version(docs),
        chunks=len(ids),
        documents=len(fragmentos),
    )
    return destino


def _actuales(docs: Path) -> dict[str, list[str]]:
    return vi.fragmentos_actuales(docs, _cargar)


def _huellas(directorio: Path) -> dict[str, str]:
    return {
        str(p.relative_to(directorio)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(directorio.rglob("*"))
        if p.is_file()
    }


@pytest.fixture
def temporal(tmp_path, monkeypatch):
    """Directorio temporal propio, para comprobar que la copia se borra."""
    d = tmp_path / "temporal"
    d.mkdir()
    monkeypatch.setattr(vi.tempfile, "tempdir", str(d))
    return d


def _verificar(docs, chroma):
    salida = io.StringIO()
    codigo = vi.verificar(docs, chroma, cargar=_cargar, salida=salida)
    return codigo, salida.getvalue()


def test_huella_no_depende_del_orden():
    assert vi.huella(["a", "b"]) == vi.huella(["b", "a"])
    assert vi.huella(["a", "b"]) != vi.huella(["a", "c"])


def test_indice_igual_sale_con_0_y_no_toca_el_original(tmp_path, temporal):
    docs = _docs(tmp_path)
    chroma = _indice(tmp_path, docs, _actuales(docs))
    antes = _huellas(chroma)

    codigo, texto = _verificar(docs, chroma)

    assert codigo == 0, texto
    assert "el índice es reproducible" in texto
    assert "| A.pdf | 1 | 1 | sí |" in texto
    assert _huellas(chroma) == antes
    assert list(temporal.iterdir()) == []


def test_distinto_numero_de_fragmentos(tmp_path, temporal):
    docs = _docs(tmp_path)
    fragmentos = _actuales(docs)
    fragmentos["A.pdf"] = fragmentos["A.pdf"] + ["Un fragmento de más en el índice."]
    chroma = _indice(tmp_path, docs, fragmentos)

    codigo, texto = _verificar(docs, chroma)

    assert codigo == 1
    assert "| A.pdf | 2 | 1 | no |" in texto
    assert "| B.pdf | 1 | 1 | sí |" in texto
    assert list(temporal.iterdir()) == []


def test_mismo_numero_y_otro_texto(tmp_path, temporal):
    docs = _docs(tmp_path)
    fragmentos = _actuales(docs)
    fragmentos["B.pdf"] = [fragmentos["B.pdf"][0] + " cambiado"]
    chroma = _indice(tmp_path, docs, fragmentos)

    codigo, texto = _verificar(docs, chroma)

    assert codigo == 1
    assert "| B.pdf | 1 | 1 | no |" in texto


def test_documento_que_falta_en_un_lado(tmp_path, temporal):
    docs = _docs(tmp_path)
    fragmentos = _actuales(docs)
    del fragmentos["B.pdf"]
    fragmentos["C.pdf"] = ["Un documento que ya no está entre los PDF del corpus."]
    chroma = _indice(tmp_path, docs, fragmentos)

    codigo, texto = _verificar(docs, chroma)

    assert codigo == 1
    assert "| B.pdf | falta | 1 | no |" in texto
    assert "| C.pdf | 1 | falta | no |" in texto


def test_otra_version_del_corpus_o_del_segmentador(tmp_path, temporal, monkeypatch):
    docs = _docs(tmp_path)
    chroma = _indice(tmp_path, docs, _actuales(docs))
    monkeypatch.setattr(vi.ingest, "SPLITTER_VERSION", 99)

    codigo, texto = _verificar(docs, chroma)

    assert codigo == 1
    assert "Versión del segmentador: índice 2, código 99" in texto


def test_borra_la_copia_aunque_falle(tmp_path, temporal):
    chroma = tmp_path / "vacio"
    chroma.mkdir()  # sin colección: get_collection falla

    with pytest.raises(Exception):
        vi.fragmentos_indice(chroma)
    assert list(temporal.iterdir()) == []


def test_sin_indice_o_sin_pdf_sale_con_2(tmp_path):
    codigo, texto = _verificar(tmp_path / "no-hay", tmp_path / "tampoco")
    assert codigo == 2
    assert "Falta" in texto
