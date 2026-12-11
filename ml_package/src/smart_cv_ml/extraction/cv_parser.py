
"""
CV Parser
---------
Extraction de texte depuis les fichiers PDF, DOCX et images.
OCR pour les documents scannés et les images.
Support des langues française et anglaise avec Tesseract.
"""

from pathlib import Path
import os
import re
import io
from typing import Union


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".tif",
    ".tiff",
    ".bmp",
}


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
    """Configure Tesseract et les langues OCR locales du projet."""

    try:
        import pytesseract
    except ImportError as exc:
        raise ImportError(
            "OCR indisponible. Installe pytesseract avec : "
            "python -m pip install pytesseract"
        ) from exc

    # Racine du projet Smart_CV_Analyzer
    project_root = Path(__file__).resolve().parents[4]

    # Dossier tessdata à la racine du projet
    default_tessdata = project_root / "tessdata"

    tessdata_dir = Path(
        os.getenv("TESSDATA_PREFIX", str(default_tessdata))
    ).expanduser().resolve()

    if not tessdata_dir.is_dir():
        raise FileNotFoundError(
            f"Dossier Tesseract introuvable : {tessdata_dir}"
        )

    # Vérification des langues nécessaires
    required_languages = [
        "fra.traineddata",
        "eng.traineddata",
    ]

    missing_languages = [
        language
        for language in required_languages
        if not (tessdata_dir / language).is_file()
    ]

    if missing_languages:
        raise FileNotFoundError(
            f"Fichiers OCR manquants dans {tessdata_dir} : "
            + ", ".join(missing_languages)
        )

    # Configuration du chemin de Tesseract
    tesseract_cmd = os.getenv(
        "TESSERACT_CMD",
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    )

    if not Path(tesseract_cmd).is_file():
        raise FileNotFoundError(
            f"Tesseract introuvable : {tesseract_cmd}"
        )

    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    # Important : définir le dossier des langues avant chaque OCR
    os.environ["TESSDATA_PREFIX"] = str(tessdata_dir)

    return pytesseract


def _ocr_image(image, languages: str = "fra+eng") -> str:
    """Applique OCR sur une image avec Tesseract."""

    pytesseract = _get_tesseract()

    # Configuration OCR sans --tessdata-dir
    config = "--psm 3"

    text = pytesseract.image_to_string(
        image,
        lang=languages,
        config=config,
    )

    return clean_extracted_text(text)


def extract_text_from_image(
    file_path: Union[str, Path],
    languages: str = "fra+eng",
) -> str:
    """Extrait le texte d'une image avec Tesseract OCR."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}"
        )

    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ImportError(
            "Pillow indisponible. Installe-le avec : "
            "python -m pip install Pillow"
        ) from exc

    with Image.open(path) as image:

        # Correction de l'orientation selon les métadonnées EXIF
        image = ImageOps.exif_transpose(image)

        # Conversion vers RGB
        image = image.convert("RGB")

        text = _ocr_image(
            image,
            languages=languages,
        )

    return clean_extracted_text(text)


def extract_text_from_pdf(
    file_path: Union[str, Path],
    languages: str = "fra+eng",
    use_ocr: bool = True,
    min_text_length: int = 30,
) -> str:
    """
    Extrait le texte d'un PDF.

    PDF numérique :
        Extraction native du texte.

    PDF scanné :
        Conversion des pages en images puis OCR.

    PDF mixte :
        OCR uniquement sur les pages contenant peu de texte.
    """

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}"
        )

    try:
        import fitz
    except ImportError as exc:
        raise ImportError(
            "PyMuPDF indisponible. Installe-le avec : "
            "python -m pip install PyMuPDF"
        ) from exc

    pages_text = []

    with fitz.open(path) as document:

        for page_number, page in enumerate(document, start=1):

            # 1. Extraction native du texte
            page_text = clean_extracted_text(
                page.get_text("text")
            )

            # 2. OCR si la page contient peu de texte
            if use_ocr and len(page_text) < min_text_length:

                try:
                    from PIL import Image

                    # Conversion de la page PDF en image haute résolution
                    pixmap = page.get_pixmap(
                        matrix=fitz.Matrix(3, 3),
                        alpha=False,
                    )

                    image_bytes = pixmap.tobytes("png")

                    with Image.open(
                        io.BytesIO(image_bytes)
                    ) as image:

                        ocr_text = _ocr_image(
                            image,
                            languages=languages,
                        )

                    # Garder le texte le plus complet
                    if len(ocr_text) > len(page_text):
                        page_text = ocr_text

                except ImportError as exc:
                    raise ImportError(
                        "Pour l'OCR PDF, installe Pillow : "
                        "python -m pip install Pillow"
                    ) from exc

            if page_text:
                pages_text.append(page_text)

    return clean_extracted_text(
        "\n\n".join(pages_text)
    )


def extract_text_from_docx(
    file_path: Union[str, Path],
) -> str:
    """Extrait le texte des paragraphes et des tableaux DOCX."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}"
        )

    try:
        from docx import Document
    except ImportError as exc:
        raise ImportError(
            "python-docx indisponible. Installe-le avec : "
            "python -m pip install python-docx"
        ) from exc

    document = Document(str(path))
    content = []

    # Extraction des paragraphes
    for paragraph in document.paragraphs:

        text = paragraph.text.strip()

        if text:
            content.append(text)

    # Extraction des tableaux
    for table in document.tables:

        for row in table.rows:

            cells = [
                cell.text.strip().replace("\n", " ")
                for cell in row.cells
            ]

            row_text = " | ".join(
                cell for cell in cells if cell
            )

            if row_text:
                content.append(row_text)

    return clean_extracted_text(
        "\n".join(content)
    )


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

    if not path.is_file():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}"
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Format non supporté : {extension}. "
            f"Formats acceptés : "
            f"{', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    # PDF : extraction native + OCR si nécessaire
    if extension == ".pdf":

        return extract_text_from_pdf(
            path,
            languages=languages,
            use_ocr=use_ocr,
        )

    # Document Word
    if extension == ".docx":

        return extract_text_from_docx(path)

    # Images : OCR
    return extract_text_from_image(
        path,
        languages=languages,
    )


def extract_cv_text(
    file_path: Union[str, Path],
) -> str:
    """Alias utilisé par le pipeline Smart CV Analyzer."""

    return extract_text(file_path)
