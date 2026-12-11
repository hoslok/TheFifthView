"""HTML and PDF document extraction with page references and table-confidence checks."""

import hashlib
import io
import re
from dataclasses import dataclass
from typing import Optional

import fitz  # PyMuPDF
import pdfplumber
import trafilatura


@dataclass
class ExtractedPassage:
    passage_text: str
    section_heading: str
    page_number: Optional[int]
    extraction_confidence: float
    passage_hash: str


def _clean_untrusted_text(text: str) -> str:
    # Strip control characters and collapse excessive whitespace.
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _chunk_text(text: str, max_chars: int = 1200) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    buf: list[str] = []
    cur = 0
    for para in paragraphs:
        if cur + len(para) > max_chars and buf:
            chunks.append("\n\n".join(buf))
            buf = [para]
            cur = len(para)
        else:
            buf.append(para)
            cur += len(para)
    if buf:
        chunks.append("\n\n".join(buf))
    return chunks


def extract_html_passages(html_bytes: bytes, url: str) -> tuple[list[ExtractedPassage], str]:
    html_str = html_bytes.decode("utf-8", errors="replace")
    extracted = trafilatura.extract(
        html_str,
        url=url,
        include_tables=True,
        include_comments=False,
        no_fallback=False,
    )
    if not extracted:
        return [], "extraction_failed"

    cleaned = _clean_untrusted_text(extracted)
    passages: list[ExtractedPassage] = []
    for chunk in _chunk_text(cleaned):
        phash = hashlib.sha256(chunk.encode("utf-8")).hexdigest()[:16]
        passages.append(
            ExtractedPassage(
                passage_text=chunk,
                section_heading="",
                page_number=None,
                extraction_confidence=0.95,
                passage_hash=phash,
            )
        )
    return passages, "trafilatura"


def extract_pdf_passages(pdf_bytes: bytes) -> tuple[list[ExtractedPassage], str]:
    passages: list[ExtractedPassage] = []
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception:
        return [], "extraction_failed"

    for page_idx in range(len(doc)):
        page = doc[page_idx]
        text = _clean_untrusted_text(page.get_text("text") or "")
        if not text:
            continue
        conf = 0.9 if len(text) > 80 else 0.4  # Low text density may indicate scanned page needing OCR
        for chunk in _chunk_text(text):
            phash = hashlib.sha256(chunk.encode("utf-8")).hexdigest()[:16]
            passages.append(
                ExtractedPassage(
                    passage_text=chunk,
                    section_heading=f"Page {page_idx + 1}",
                    page_number=page_idx + 1,
                    extraction_confidence=conf,
                    passage_hash=phash,
                )
            )

    # Extract structured tables with pdfplumber and flag uncertain alignment.
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page_idx, p in enumerate(pdf.pages[:30]):
                tables = p.extract_tables() or []
                for t_idx, table in enumerate(tables):
                    if not table or len(table) < 2:
                        continue
                    col_counts = {len(r) for r in table if r}
                    aligned = len(col_counts) == 1
                    conf = 0.9 if aligned else 0.35
                    rows_txt = [
                        " | ".join((cell or "").strip().replace("\n", " ") for cell in row)
                        for row in table
                        if row
                    ]
                    table_txt = f"[PDF Table p.{page_idx + 1} #{t_idx + 1}]\n" + "\n".join(rows_txt)
                    phash = hashlib.sha256(table_txt.encode("utf-8")).hexdigest()[:16]
                    passages.append(
                        ExtractedPassage(
                            passage_text=table_txt,
                            section_heading=f"Table p.{page_idx + 1}",
                            page_number=page_idx + 1,
                            extraction_confidence=conf,
                            passage_hash=phash,
                        )
                    )
    except Exception:
        pass

    return passages, "pymupdf+pdfplumber"
