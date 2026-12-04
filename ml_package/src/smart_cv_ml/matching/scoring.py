"""Score d'aide à la décision : compétences, similarité, expérience, localisation."""

import re
from typing import Dict, List, Optional, Any

from smart_cv_ml.extraction.skills import extract_skills
from smart_cv_ml.preprocessing.text import normalize_for_matching


def _normalize_location(value: Optional[str]) -> str:
    if not value:
        return ""
    return normalize_for_matching(str(value))


def _extract_years(text: str) -> float:
    """Extract an approximate number of experience years."""
    patterns = [
        r"(\d+(?:[.,]\d+)?)\s*(?:ans|années|annees|years?)\s*(?:d['’ ]?)?(?:expérience|experience|of experience)",
        r"(?:expérience|experience)\s*(?:professionnelle)?\s*(?:de|:)?\s*(\d+(?:[.,]\d+)?)\s*(?:ans|années|annees|years?)",
    ]

    values = []
    for pattern in patterns:
        for match in re.findall(pattern, text, flags=re.IGNORECASE):
            try:
                values.append(float(match.replace(",", ".")))
            except ValueError:
                continue

    return max(values, default=0.0)


def _similarity(text_a: str, text_b: str) -> float:
    """Calculate token-based Jaccard similarity."""
    tokens_a = set(normalize_for_matching(text_a).split())
    tokens_b = set(normalize_for_matching(text_b).split())

    if not tokens_a or not tokens_b:
        return 0.0

    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def _score_experience(cv_text: str, job_text: str) -> float:
    required_years = _extract_years(job_text)
    candidate_years = _extract_years(cv_text)

    if required_years == 0:
        return 100.0

    return min(candidate_years / required_years, 1.0) * 100


def _score_location(
    candidate_location: Optional[str],
    job_location: Optional[str],
) -> float:
    candidate = _normalize_location(candidate_location)
    job = _normalize_location(job_location)

    if not candidate or not job:
        return 50.0

    if candidate == job or candidate in job or job in candidate:
        return 100.0

    if "remote" in job or "teletravail" in job:
        return 100.0

    return 0.0


def calculate_match_score(
    cv_text: str,
    job_text: str,
    candidate_location: Optional[str] = None,
    job_location: Optional[str] = None,
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Calculate a CV/job compatibility score.

    Returns a score from 0 to 100 and detailed explanations.
    """
    cv_text = cv_text or ""
    job_text = job_text or ""

    weights = weights or {
        "skills": 0.50,
        "similarity": 0.20,
        "experience": 0.20,
        "location": 0.10,
    }

    if set(weights) != {"skills", "similarity", "experience", "location"}:
        raise ValueError("Weights must contain skills, similarity, experience and location.")

    if any(value < 0 for value in weights.values()) or sum(weights.values()) <= 0:
        raise ValueError("Weights must be non-negative and their sum must be positive.")

    total_weight = sum(weights.values())
    normalized_weights = {
        key: value / total_weight for key, value in weights.items()
    }

    cv_skills = set(extract_skills(cv_text))
    job_skills = set(extract_skills(job_text))

    if job_skills:
        common_skills = sorted(cv_skills & job_skills)
        missing_skills = sorted(job_skills - cv_skills)
        skills_score = len(common_skills) / len(job_skills) * 100
    else:
        common_skills = []
        missing_skills = []
        skills_score = 0.0

    similarity_score = _similarity(cv_text, job_text) * 100
    experience_score = _score_experience(cv_text, job_text)
    location_score = _score_location(candidate_location, job_location)

    components = {
        "skills": skills_score,
        "similarity": similarity_score,
        "experience": experience_score,
        "location": location_score,
    }

    final_score = sum(
        components[key] * normalized_weights[key]
        for key in components
    )

    return {
        "match_score": round(final_score, 2),
        "components": {
            key: round(value, 2)
            for key, value in components.items()
        },
        "matched_skills": common_skills,
        "missing_skills": missing_skills,
        "candidate_skills": sorted(cv_skills),
        "required_skills": sorted(job_skills),
        "recommendation": (
            "Excellent match" if final_score >= 80
            else "Good match" if final_score >= 60
            else "Partial match" if final_score >= 40
            else "Low match"
        ),
    }


def calculate_skill_match(
    candidate_skills: List[str],
    required_skills: List[str],
) -> Dict[str, Any]:
    """Calculate compatibility using skill lists only."""
    candidate = set(candidate_skills)
    required = set(required_skills)

    matched = sorted(candidate & required)
    missing = sorted(required - candidate)

    score = (
        len(matched) / len(required) * 100
        if required else 0.0
    )

    return {
        "score": round(score, 2),
        "matched_skills": matched,
        "missing_skills": missing,
    }


def calculate_match_percentage(cv_text: str, job_text: str) -> float:
    """Return only the final CV/job match percentage."""
    return calculate_match_score(cv_text, job_text)["match_score"]
