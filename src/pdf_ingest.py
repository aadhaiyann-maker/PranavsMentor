import re
from typing import Dict, List

import fitz


def extract_pdf_pages(pdf_path: str) -> List[Dict]:
    """Extract text from a PDF while preserving 1-based page numbers."""
    pages = []
    with fitz.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append({"page": page_number, "text": text})
    return pages


def split_into_chunks(
    pages: List[Dict],
    chunk_size: int = 1200,
    overlap: int = 200,
) -> List[Dict]:
    """Split page text into overlapping chunks without losing page numbers."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be between zero and chunk_size - 1")

    chunks = []
    for page in pages:
        text = re.sub(r"\s+", " ", page["text"]).strip()
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunks.append({"page": page["page"], "text": text[start:end]})
            if end >= len(text):
                break
            start = end - overlap
    return chunks


def process_pdf(pdf_path: str) -> List[Dict]:
    """Extract and chunk a PDF book."""
    return split_into_chunks(extract_pdf_pages(pdf_path))
