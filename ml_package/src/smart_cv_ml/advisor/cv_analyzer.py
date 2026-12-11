
from .job_requirements import extract_skills, extract_job_requirements


def analyze_cv_against_job(
    cv_text: str,
    job_description: str,
    cv_skills: list[str] | None = None,
    job_skills: list[str] | None = None,
) -> dict:
    """
    Analyse localement un CV par rapport à une offre.
    Ne modifie pas le CV et n'invente aucune compétence.
    """

    if not cv_text or not cv_text.strip():
        raise ValueError("Le texte du CV est vide.")

    if not job_description or not job_description.strip():
        raise ValueError("La description de l'offre est vide.")

    detected_cv_skills = cv_skills or extract_skills(cv_text)
    detected_job_skills = job_skills or extract_job_requirements(
        job_description
    )["detected_skills"]

    cv_set = {s.strip().lower() for s in detected_cv_skills if s.strip()}
    job_set = {s.strip().lower() for s in detected_job_skills if s.strip()}

    matched = sorted(cv_set.intersection(job_set))
    missing = sorted(job_set.difference(cv_set))
    extra = sorted(cv_set.difference(job_set))

    if job_set:
        coverage = round((len(matched) / len(job_set)) * 100, 2)
    else:
        coverage = None

    return {
        "matched_skills": matched,
        "skills_to_verify": missing,
        "other_cv_skills": extra,
        "job_skills_count": len(job_set),
        "cv_skills_count": len(cv_set),
        "matched_skills_count": len(matched),
        "skills_coverage_percent": coverage,
        "warning": (
            "Une compétence absente du texte peut exister réellement. "
            "Le candidat doit la vérifier avant de l'ajouter."
        ),
    }
