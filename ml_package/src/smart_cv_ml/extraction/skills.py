
import re
from typing import Dict, List, Optional

from smart_cv_ml.preprocessing.text import normalize_for_matching


# Canonical skill -> accepted expressions.
SKILL_TAXONOMY: Dict[str, List[str]] = {
    # Programming languages
    "Python": ["python"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript"],
    "C": ["language c", "programmation c"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "c sharp"],
    "PHP": ["php"],
    "R": ["r programming", "langage r"],
    "SQL": ["sql", "structured query language"],

    # Data and AI
    "Machine Learning": ["machine learning", "apprentissage automatique"],
    "Deep Learning": ["deep learning", "apprentissage profond"],
    "Artificial Intelligence": [
        "artificial intelligence",
        "intelligence artificielle",
        "ia",
    ],
    "Data Science": ["data science", "science des donnees"],
    "Data Analysis": ["data analysis", "analyse de donnees"],
    "Natural Language Processing": [
        "natural language processing",
        "nlp",
        "traitement du langage naturel",
    ],
    "Computer Vision": ["computer vision", "vision par ordinateur"],
    "Generative AI": ["generative ai", "ia generative"],
    "LLM": ["llm", "large language model", "large language models"],

    # Frameworks and libraries
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi"],
    "React": ["react", "reactjs"],
    "Angular": ["angular"],
    "Node.js": ["node.js", "nodejs"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Scikit-learn": ["scikit-learn", "sklearn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Spark": ["apache spark", "pyspark", "spark"],
    "Hadoop": ["hadoop"],
    "Kafka": ["apache kafka", "kafka"],
    "Airflow": ["apache airflow", "airflow"],
    "LangChain": ["langchain"],
    "Streamlit": ["streamlit"],

    # Databases
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "SQL Server": ["sql server", "microsoft sql server"],
    "MongoDB": ["mongodb", "mongo db"],
    "Oracle": ["oracle database", "oracle sql"],
    "Redis": ["redis"],
    "Elasticsearch": ["elasticsearch"],

    # Cloud, DevOps and Big Data
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Git": ["git"],
    "GitHub": ["github"],
    "GitLab": ["gitlab"],
    "Linux": ["linux"],
    "Azure": ["microsoft azure", "azure"],
    "AWS": ["amazon web services", "aws"],
    "Google Cloud": ["google cloud", "gcp"],
    "CI/CD": ["ci/cd", "continuous integration", "continuous delivery"],
    "Delta Lake": ["delta lake"],
    "MinIO": ["minio"],
    "Apache NiFi": ["apache nifi", "nifi"],

    # BI and office tools
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Excel": ["microsoft excel", "excel"],
    "Microsoft Office": ["microsoft office", "office suite"],

    # Development concepts
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    ".NET": [".net", "dotnet"],
    "ASP.NET Core": ["asp.net core"],
    "REST API": ["rest api", "restful api", "api rest"],
    "Microservices": ["microservices", "architecture microservices"],

    # Soft skills
    "Communication": ["communication", "communication skills"],
    "Leadership": ["leadership", "leadership skills"],
    "Teamwork": ["teamwork", "team work", "travail en equipe"],
    "Problem Solving": ["problem solving", "resolution de problemes"],
    "Project Management": ["project management", "gestion de projet"],
    "Time Management": ["time management", "gestion du temps"],
    "Adaptability": ["adaptability", "adaptabilite"],
}


SKILL_CATEGORIES: Dict[str, List[str]] = {
    "programming_languages": [
        "Python", "Java", "JavaScript", "TypeScript",
        "C", "C++", "C#", "PHP", "R", "SQL",
    ],
    "data_ai": [
        "Machine Learning", "Deep Learning",
        "Artificial Intelligence", "Data Science",
        "Data Analysis", "Natural Language Processing",
        "Computer Vision", "Generative AI", "LLM",
    ],
    "frameworks": [
        "Django", "Flask", "FastAPI", "React", "Angular",
        "Node.js", "TensorFlow", "PyTorch", "Scikit-learn",
        "Pandas", "NumPy", "Spark", "Hadoop", "Kafka",
        "Airflow", "LangChain", "Streamlit",
    ],
    "databases": [
        "PostgreSQL", "MySQL", "SQL Server", "MongoDB",
        "Oracle", "Redis", "Elasticsearch",
    ],
    "cloud_devops_bigdata": [
        "Docker", "Kubernetes", "Git", "GitHub", "GitLab",
        "Linux", "Azure", "AWS", "Google Cloud", "CI/CD",
        "Delta Lake", "MinIO", "Apache NiFi",
    ],
    "bi_tools": [
        "Power BI", "Tableau", "Excel", "Microsoft Office",
    ],
    "development": [
        "HTML", "CSS", ".NET", "ASP.NET Core",
        "REST API", "Microservices",
    ],
    "soft_skills": [
        "Communication", "Leadership", "Teamwork",
        "Problem Solving", "Project Management",
        "Time Management", "Adaptability",
    ],
}


def _normalize_text(text: str) -> str:
    """Normalize text using the project's shared preprocessing function."""
    return normalize_for_matching(text)


def _contains_term(text: str, term: str) -> bool:
    """Match a complete expression, allowing flexible whitespace."""
    normalized_term = _normalize_text(term)

    if not normalized_term:
        return False

    escaped = re.escape(normalized_term)
    escaped = escaped.replace(r"\ ", r"\s+")

    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return re.search(pattern, text) is not None


def extract_skills(text: Optional[str]) -> List[str]:
    """
    Extract unique canonical skills from CV or job-offer text.

    The returned skills follow the taxonomy order.
    """
    if not isinstance(text, str) or not text.strip():
        return []

    normalized_text = _normalize_text(text)

    if not normalized_text:
        return []

    found_skills = []

    for skill, aliases in SKILL_TAXONOMY.items():
        if any(
            _contains_term(normalized_text, alias)
            for alias in aliases
        ):
            found_skills.append(skill)

    return found_skills


def extract_skills_detailed(text: Optional[str]) -> Dict[str, List[str]]:
    """Extract skills and group them into predefined categories."""
    skills = set(extract_skills(text))

    return {
        category: [
            skill for skill in category_skills
            if skill in skills
        ]
        for category, category_skills in SKILL_CATEGORIES.items()
    }


def count_skills(text: Optional[str]) -> int:
    """Return the number of unique skills detected."""
    return len(extract_skills(text))


def get_skill_statistics(text: Optional[str]) -> Dict[str, object]:
    """Return a summary of extracted skills and their categories."""
    detailed = extract_skills_detailed(text)
    skills = extract_skills(text)

    category_counts = {
        category: len(category_skills)
        for category, category_skills in detailed.items()
    }

    return {
        "total_skills": len(skills),
        "skills": skills,
        "categories": detailed,
        "category_counts": category_counts,
    }
