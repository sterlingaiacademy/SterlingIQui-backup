"""
Knowledge Base (RAG) Store for institutional syllabi, academic templates,
and approved reference documents (.pdf, .txt, .md).
"""

import io
import re
from typing import Dict, List
from pypdf import PdfReader


_DOCUMENTS: List[Dict[str, str]] = []
_CHUNKS: List[Dict[str, str]] = []


def _extract_pdf_text(raw_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(raw_bytes))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        if txt:
            pages.append(f"[Page {i}]\n{txt}")
    return "\n\n".join(pages)


def _chunk_text(text: str, doc_name: str, chunk_size: int = 900, overlap: int = 120) -> List[Dict[str, str]]:
    cleaned = re.sub(r"\s+\n", "\n", text).strip()
    if not cleaned:
        return []
    chunks = []
    start = 0
    idx = 1
    while start < len(cleaned):
        end = start + chunk_size
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append({"doc_name": doc_name, "chunk_id": f"{doc_name}#c{idx}", "text": piece})
            idx += 1
        start += max(1, chunk_size - overlap)
    return chunks


def add_document(name: str, doc_type: str, content_bytes: bytes, is_pdf: bool = False) -> Dict[str, object]:
    """Index a syllabus, template, or reference document into the in-memory RAG store."""
    text = _extract_pdf_text(content_bytes) if is_pdf else content_bytes.decode("utf-8", errors="ignore")
    text = text.strip()
    if not text:
        raise ValueError(f"No readable text found in '{name}'.")

    # Replace any existing doc with the same name
    remove_document(name)

    new_chunks = _chunk_text(text, name)
    _DOCUMENTS.append({
        "name": name,
        "doc_type": doc_type or "reference",
        "chars": str(len(text)),
        "chunks": str(len(new_chunks)),
    })
    _CHUNKS.extend(new_chunks)
    return {"name": name, "doc_type": doc_type, "chars": len(text), "chunks": len(new_chunks)}


def remove_document(name: str) -> None:
    global _DOCUMENTS, _CHUNKS
    _DOCUMENTS = [d for d in _DOCUMENTS if d["name"] != name]
    _CHUNKS = [c for c in _CHUNKS if c["doc_name"] != name]


def clear_documents() -> None:
    _DOCUMENTS.clear()
    _CHUNKS.clear()


def list_documents() -> List[Dict[str, str]]:
    return list(_DOCUMENTS)


def retrieve_relevant_chunks(query: str, top_k: int = 4) -> List[Dict[str, str]]:
    """Simple keyword-overlap retrieval over indexed institutional documents."""
    if not _CHUNKS:
        return []
    tokens = {t for t in re.findall(r"[a-z0-9]{3,}", query.lower())}
    if not tokens:
        return _CHUNKS[:top_k]

    scored = []
    for ch in _CHUNKS:
        ch_tokens = set(re.findall(r"[a-z0-9]{3,}", ch["text"].lower()))
        overlap = len(tokens & ch_tokens)
        scored.append((overlap, ch))

    scored.sort(key=lambda item: item[0], reverse=True)
    # Return top_k even if overlap is 0 so uploaded syllabus is still grounded
    return [item[1] for item in scored[:top_k]]
