
from smart_cv_ml.extraction.skills import (
    extract_skills,
    extract_skills_detailed,
)


def test_extract_technical_skills():
    text = """
    Développeur Python avec expérience en SQL,
    Django, React et PostgreSQL.
    """

    skills = extract_skills(text)

    assert "Python" in skills
    assert "SQL" in skills
    assert "Django" in skills
    assert "React" in skills
    assert "PostgreSQL" in skills


def test_extract_ai_skills():
    text = """
    Experience in Machine Learning, Deep Learning,
    Data Science and Natural Language Processing.
    """

    skills = extract_skills(text)

    assert "Machine Learning" in skills
    assert "Deep Learning" in skills
    assert "Data Science" in skills
    assert "Natural Language Processing" in skills


def test_avoid_partial_word_matches():
    text = "I enjoy programming and working with databases."

    skills = extract_skills(text)

    assert "Java" not in skills
    assert "R" not in skills
    assert "SQL" not in skills


def test_empty_text():
    assert extract_skills("") == []
    assert extract_skills(None) == []


def test_detailed_categories():
    text = "Python, Power BI, Docker and teamwork"

    result = extract_skills_detailed(text)

    assert "Python" in result["programming_languages"]
    assert "Power BI" in result["bi_tools"]
    assert "Docker" in result["cloud_devops_bigdata"]
    assert "Teamwork" in result["soft_skills"]
