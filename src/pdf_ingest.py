
import fitz
import re
from typing import List, Dict


def extract_pdf_pages(pdf_path: str) -> List[Dict]:
    """Extract text from a PDF while preserving page numbers."""
        pages = []

            document = fitz.open(pdf_path)

                for page_number, page in enumerate(document, start=1):
                        text = page.get_text("text").strip()

                                if text:
                                            pages.append({
                                                            "page": page_number,
                                                                            "text": text
                                                                                        })

                                                                                            document.close()
                                                                                                return pages


                                                                                                def split_into_chunks(
                                                                                                    pages: List[Dict],
                                                                                                        chunk_size: int = 1200,
                                                                                                            overlap: int = 200
                                                                                                            ) -> List[Dict]:
                                                                                                                """Split extracted pages into overlapping chunks."""
                                                                                                                    chunks = []

                                                                                                                        for page in pages:
                                                                                                                                text = re.sub(r"\s+", " ", page["text"]).strip()

                                                                                                                                        start = 0
                                                                                                                                                while start < len(text):
                                                                                                                                                            end = start + chunk_size

                                                                                                                                                                        chunks.append({
                                                                                                                                                                                        "page": page["page"],
                                                                                                                                                                                                        "text": text[start:end]
                                                                                                                                                                                                                    })

                                                                                                                                                                                                                                if end >= len(text):
                                                                                                                                                                                                                                                break

                                                                                                                                                                                                                                                            start = end - overlap

                                                                                                                                                                                                                                                                return chunks


                                                                                                                                                                                                                                                                def process_pdf(pdf_path: str) -> List[Dict]:
                                                                                                                                                                                                                                                                    """Extract and chunk a PDF book."""
                                                                                                                                                                                                                                                                        pages = extract_pdf_pages(pdf_path)
                                                                                                                                                                                                                                                                            return split_into_chunks(pages)
                                                                                                                                                                                                                                                                            