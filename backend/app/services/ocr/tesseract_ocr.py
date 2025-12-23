from __future__ import annotations

import pytesseract
from PIL import Image


class TesseractOcr:
    def image_to_text(self, image: Image.Image) -> str:
        return pytesseract.image_to_string(image)
