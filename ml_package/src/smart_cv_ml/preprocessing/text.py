import re
import unicodedata


def normalize_unicode(text: str) -> str:
    """Normalize Unicode characters without removing accents."""
    if not isinstance(text, str):
        return ""

    return unicodedata.normalize("NFKC", text)


def clean_text(text: str) -> str:
    """
    Clean CV or job-offer text while preserving technical terms.

    Examples:
        - Multiple spaces become one space.
        - Windows line breaks are normalized.
        - C++, C#, .NET and Node.js are preserved.
    """
    text = normalize_unicode(text)

    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove URLs and email addresses only in a later
    # anonymization step, not in general text cleaning.
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def normalize_for_matching(text: str) -> str:
    """
    Create a lowercase version for text matching.

    Accents are removed to support French variants:
    expérience -> experience
    développeur -> developpeur

    Technical symbols are preserved.
    """
    text = clean_text(text).lower()

    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    return text


def tokenize(text: str) -> list[str]:
    """Split normalized text into tokens while preserving technical terms."""
    text = normalize_for_matching(text)

    pattern = r"\.net|node\.js|c\+\+|c#|[a-z0-9]+(?:[._+#-][a-z0-9+#]+)*"

    return re.findall(pattern, text)
