
import re
import unicodedata


SKILL_CATALOG = {
    "python": ["python"],
    "java": ["java"],
    "javascript": ["javascript", "js"],
    "typescript": ["typescript"],
    "sql": ["sql", "structured query language"],
    "nosql": ["nosql"],
    "machine learning": ["machine learning", "apprentissage automatique"],
    "deep learning": ["deep learning", "apprentissage profond"],
    "artificial intelligence": ["artificial intelligence", "intelligence artificielle", "ai"],
    "data analysis": ["data analysis", "analyse de données"],
    "data engineering": ["data engineering", "ingenierie des données"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "tensorflow": ["tensorflow"],
    "pytorch": ["pytorch"],
    "spark": ["apache spark", "pyspark", "spark"],
    "hadoop": ["hadoop"],
    "kafka": ["kafka", "apache kafka"],
    "docker": ["docker"],
    "kubernetes": ["kubernetes", "k8s"],
    "airflow": ["airflow", "apache airflow"],
    "git": ["git", "github", "gitlab"],
    "linux": ["linux"],
    "power bi": ["power bi"],
    "tableau": ["tableau"],
    "excel": ["excel", "microsoft excel"],
    "django": ["django"],
    "flask": ["flask"],
    "fastapi": ["fastapi"],
    "react": ["react", "react.js"],
    "angular": ["angular"],
    "vue.js": ["vue.js", "vuejs"],
    "html": ["html"],
    "css": ["css"],
    "php": ["php"],
    "laravel": ["laravel"],
    "communication": ["communication"],
    "teamwork": ["teamwork", "travail en équipe"],
    "project management": ["project management", "gestion de projet"],
}


def normalize_text(text: str) -> str:
    """Normalise le texte pour faciliter la comparaison."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.lower()


def _contains_term(text: str, term: str) -> bool:
    pattern = rf"(?<![a-z0-9+#]){re.escape(term.lower())}(?![a-z0-9+#])"
    return re.search(pattern, text) is not None


def extract_skills(text: str) -> list[str]:
    """Retourne les compétences reconnues dans un texte."""
    normalized = normalize_text(text)
    found = []

    for skill, aliases in SKILL_CATALOG.items():
        if any(_contains_term(normalized, alias) for alias in aliases):
            found.append(skill)

    return sorted(set(found))


def extract_job_requirements(job_description: str) -> dict:
    """Extrait les compétences détectées dans une offre."""
    skills = extract_skills(job_description)

    return {
        "detected_skills": skills,
        "skills_count": len(skills),
        "source": "local_skill_dictionary",
    }
