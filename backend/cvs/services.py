
from django.utils import timezone

from smart_cv_ml.extraction.cv_parser import extract_cv_text
from smart_cv_ml.extraction.skills import (
    extract_skills_original,
    get_skill_statistics,
)
from smart_cv_ml.preprocessing.text import clean_text


def analyze_cv(cv):
    """Extract CV text, skills and statistics."""

    cv.status = "processing"
    cv.error_message = ""
    cv.save(update_fields=["status", "error_message", "updated_at"])

    try:
        extracted_text = extract_cv_text(cv.file.path)
        extracted_text = clean_text(extracted_text)

        if not extracted_text.strip():
            raise ValueError(
                "Aucun texte n'a pu être extrait de ce CV."
            )

        statistics = get_skill_statistics(extracted_text)
        original_skills = extract_skills_original(extracted_text)

        # Keep canonical skills in the database field used by matching.
        canonical_skills = statistics["skills"]

        extracted_data = {
            "total_skills": len(original_skills),
            "categories": statistics["categories"],
            "category_counts": statistics["category_counts"],
            "original_skills": original_skills,
        }

        cv.extracted_text = extracted_text
        cv.text_length = len(extracted_text)
        cv.skills = canonical_skills
        cv.extracted_data = extracted_data
        cv.status = "analyzed"
        cv.error_message = ""
        cv.analyzed_at = timezone.now()

        cv.save(
            update_fields=[
                "extracted_text",
                "text_length",
                "skills",
                "extracted_data",
                "status",
                "error_message",
                "analyzed_at",
                "updated_at",
            ]
        )

    except Exception as exc:
        cv.status = "failed"
        cv.error_message = str(exc)[:2000]
        cv.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

    return cv
