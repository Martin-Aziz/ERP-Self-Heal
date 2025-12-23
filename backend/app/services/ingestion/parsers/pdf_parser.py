from __future__ import annotations

import io

import pdfplumber
from PIL import Image

from app.services.ocr.tesseract_ocr import TesseractOcr


def extract_pdf_text(content: bytes) -> str:
    # First attempt: native text extraction
    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            if t.strip():
                text_parts.append(t)

    extracted = "\n\n".join(text_parts).strip()
    if extracted:
        return extracted

    # Fallback: OCR
    ocr = TesseractOcr()
    ocr_text: list[str] = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            pil_img = page.to_image(resolution=200).original
            if not isinstance(pil_img, Image.Image):
                continue
            ocr_text.append(ocr.image_to_text(pil_img))
    return "\n\n".join(ocr_text).strip()
