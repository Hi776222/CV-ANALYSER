
"""
CV Parser
---------
Extraction de texte depuis les fichiers PDF, DOCX et images.
OCR pour les documents scannés et les images.
"""

from pathlib import Path
import os
import re
from typing import Union


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}


def clean_extracted_text(text: str) -> str:
    """Nettoie le texte extrait sans supprimer les retours à la ligne utiles."""
    if not text:
        return ""

    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def _get_tesseract():
    """Configure Tesseract si son chemin est défini dans les variables système."""
    try:
        import pytesseract
    except ImportError as exc:
        raise ImportError(
            "OCR indisponible. Installe pytesseract avec : "
            "python -m pip install pytesseract"
        ) from exc

    tesseract_cmd = os.getenv("TESSERACT_CMD")
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    return pytesseract


def extract_text_from_image(
    file_path: Union[str, Path],
    languages: str = "fra+eng",
) -> str:
    """Extrait le texte d'une image avec Tesseract OCR."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ImportError(
            "Pillow indisponible. Installe-le avec : "
            "python -m pip install Pillow"
        ) from exc

    pytesseract = _get_tesseract()

    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")
        text = pytesseract.image_to_string(image, lang=languages)

    return clean_extracted_text(text)


def extract_text_from_pdf(
    file_path: Union[str, Path],
    languages: str = "fra+eng",
    use_ocr: bool = True,
    min_text_length: int = 30,
) -> str:
    """
    Extrait le texte d'un PDF.
    Si une page contient peu de texte, applique OCR sur cette page.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise ImportError(
            "PyMuPDF indisponible. Installe-le avec : "
            "python -m pip install PyMuPDF"
        ) from exc

    pages_text = []

    with fitz.open(path) as document:
        for page_number, page in enumerate(document, start=1):
            page_text = clean_extracted_text(page.get_text("text"))

            if use_ocr and len(page_text) < min_text_length:
                try:
                    from PIL import Image
                    import io

                    pixmap = page.get_pixmap(
                        matrix=fitz.Matrix(2, 2),
                        alpha=False,
                    )
                    image_bytes = pixmap.tobytes("png")

                    with Image.open(io.BytesIO(image_bytes)) as image:
                        ocr_text = _get_tesseract().image_to_string(
                            image,
                            lang=languages,
                        )

                    ocr_text = clean_extracted_text(ocr_text)

                    if len(ocr_text) > len(page_text):
                        page_text = ocr_text

                except ImportError as exc:
                    raise ImportError(
                        "Pour l'OCR PDF, installe Pillow : "
                        "python -m pip install Pillow"
                    ) from exc

            if page_text:
                pages_text.append(page_text)

    return clean_extracted_text("\n\n".join(pages_text))


def extract_text_from_docx(file_path: Union[str, Path]) -> str:
    """Extrait le texte des paragraphes et des tableaux d'un fichier DOCX."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    try:
        from docx import Document
    except ImportError as exc:
        raise ImportError(
            "python-docx indisponible. Installe-le avec : "
            "python -m pip install python-docx"
        ) from exc

    document = Document(str(path))
    content = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            content.append(text)

    for table in document.tables:
        for row in table.rows:
            cells = [
                cell.text.strip().replace("\n", " ")
                for cell in row.cells
            ]
            row_text = " | ".join(cell for cell in cells if cell)
            if row_text:
                content.append(row_text)

    return clean_extracted_text("\n".join(content))


def extract_text(
    file_path: Union[str, Path],
    languages: str = "fra+eng",
    use_ocr: bool = True,
) -> str:
    """
    Fonction principale.
    Détecte automatiquement le format PDF, DOCX ou image.
    Retourne le texte extrait.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Format non supporté : {extension}. "
            f"Formats acceptés : {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if extension == ".pdf":
        return extract_text_from_pdf(
            path,
            languages=languages,
            use_ocr=use_ocr,
        )

    if extension == ".docx":
        return extract_text_from_docx(path)

    return extract_text_from_image(path, languages=languages)


# Alias pratiques pour garder une API simple dans le projet.
def extract_cv_text(file_path: Union[str, Path]) -> str:
    return extract_text(file_path)
