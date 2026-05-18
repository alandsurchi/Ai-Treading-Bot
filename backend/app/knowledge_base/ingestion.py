from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None

try:
    from docx import Document as DocxDocument
except ImportError:  # pragma: no cover
    DocxDocument = None

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

try:
    import pytesseract
except ImportError:  # pragma: no cover
    pytesseract = None

try:
    from pdf2image import convert_from_path
except ImportError:  # pragma: no cover
    convert_from_path = None


@dataclass
class ParsedContent:
    title: str
    content: str
    meta: dict


def _extract_captions(text: str) -> list[str]:
    captions: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if re.match(r"^(figure|fig\.|table)\s+\d+", line, flags=re.IGNORECASE):
            captions.append(line)
    return captions


def _read_text_file(path: Path) -> ParsedContent:
    content = path.read_text(encoding="utf-8", errors="ignore")
    title = path.stem
    return ParsedContent(title=title, content=content.strip(), meta={})


def _read_markdown_file(path: Path) -> ParsedContent:
    content = path.read_text(encoding="utf-8", errors="ignore")
    title = path.stem
    for line in content.splitlines():
        if line.startswith("# "):
            title = line.lstrip("# ").strip()
            break
    return ParsedContent(title=title, content=content.strip(), meta={})


def _read_docx_file(path: Path) -> ParsedContent:
    if DocxDocument is None:
        raise RuntimeError("python-docx is required to parse DOCX files")

    document = DocxDocument(str(path))
    paragraphs = [para.text for para in document.paragraphs if para.text]

    tables: list[list[str]] = []
    for table in document.tables:
        for row in table.rows:
            tables.append([cell.text for cell in row.cells])

    content = "\n".join(paragraphs).strip()
    meta = {"tables": tables}
    return ParsedContent(title=path.stem, content=content, meta=meta)


def _read_pdf_file(path: Path) -> ParsedContent:
    if pdfplumber is None:
        raise RuntimeError("pdfplumber is required to parse PDF files")

    text_sections: list[str] = []
    tables: list[list[list[str]]] = []
    captions: list[str] = []

    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_sections.append(page_text)
            captions.extend(_extract_captions(page_text))
            try:
                page_tables = page.extract_tables() or []
                tables.extend(page_tables)
            except Exception:
                continue

    content = "\n".join(section for section in text_sections if section).strip()
    if not content:
        content = _ocr_pdf(path)

    meta = {
        "tables": tables[:10],
        "captions": captions,
        "page_count": len(text_sections),
    }
    return ParsedContent(title=path.stem, content=content, meta=meta)


def _ocr_pdf(path: Path) -> str:
    if convert_from_path is None or pytesseract is None:
        raise RuntimeError("pdf2image and pytesseract are required for OCR PDFs")

    images = convert_from_path(str(path), dpi=200)
    extracted: list[str] = []
    for image in images:
        extracted.append(_ocr_image(image))
    return "\n".join(extracted).strip()


def _ocr_image(image) -> str:
    if pytesseract is None:
        raise RuntimeError("pytesseract is required for OCR image extraction")
    return pytesseract.image_to_string(image)


def _read_image_file(path: Path) -> ParsedContent:
    if Image is None:
        raise RuntimeError("Pillow is required to parse image files")

    image = Image.open(path)
    content = _ocr_image(image)
    meta = {"image_size": image.size}
    return ParsedContent(title=path.stem, content=content.strip(), meta=meta)


def parse_file(path: Path) -> ParsedContent:
    suffix = path.suffix.lower()
    if suffix in {".txt"}:
        return _read_text_file(path)
    if suffix in {".md", ".markdown"}:
        return _read_markdown_file(path)
    if suffix in {".docx"}:
        return _read_docx_file(path)
    if suffix in {".pdf"}:
        return _read_pdf_file(path)
    if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        return _read_image_file(path)

    raise RuntimeError(f"Unsupported file type: {suffix}")
