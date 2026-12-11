
from django.utils import timezone

from smart_cv_ml.extraction.cv_parser import extract_cv_text
from smart_cv_ml.extraction.skills import get_skill_statistics
from smart_cv_ml.preprocessing.text import clean_text


def analyze_cv(cv):
    """
    Extract text and skills from an uploaded CV.
    Update the CV analysis fields in the database.
    """

    cv.status = "processing"
    cv.error_message = ""
    cv.save(update_fields=["status", "error_message", "updated_at"])

    try:
        # 1. Extract text from PDF, DOCX or image
        extracted_text = extract_cv_text(cv.file.path)

        # 2. Clean extracted text
        extracted_text = clean_text(extracted_text)

        if not extracted_text.strip():
            raise ValueError(
                "Aucun texte n'a pu être extrait de ce CV."
            )

        # 3. Extract skills and statistics
        statistics = get_skill_statistics(extracted_text)

        skills = statistics["skills"]

        # 4. Store structured analysis
        extracted_data = {
            "total_skills": statistics["total_skills"],
            "categories": statistics["categories"],
            "category_counts": statistics["category_counts"],
        }

        # 5. Update CV
        cv.extracted_text = extracted_text
        cv.text_length = len(extracted_text)
        cv.skills = skills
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
