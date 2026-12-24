
import re
from typing import Dict, List, Optional

from smart_cv_ml.preprocessing.text import normalize_for_matching


# Canonical skill -> expressions accepted for matching.
# Keep aliases specific to avoid detecting unrelated words.
SKILL_TAXONOMY: Dict[str, List[str]] = {
    # Programming languages
    "Python": ["python"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript"],
    "C": ["langage c", "language c", "programmation c"],
    "C++": ["c++", "cpp"],
    "C/C++": ["c/c++"],
    "C#": ["c#", "c sharp"],
    "PHP": ["php"],
    "R": ["r programming", "langage r"],
    "SQL": ["sql", "structured query language"],

    # Data and AI
    "Machine Learning": ["machine learning", "apprentissage automatique"],
    "Deep Learning": ["deep learning", "apprentissage profond"],
    "Artificial Intelligence": [
        "artificial intelligence", "intelligence artificielle"
    ],
    "Data Science": ["data science", "science des donnees"],
    "Data Analysis": ["data analysis", "analyse de donnees", "analyse des donnees"],
    "Data Engineering": ["data engineering", "ingenierie des donnees"],
    "Natural Language Processing": [
        "natural language processing", "nlp",
        "traitement du langage naturel"
    ],
    "Computer Vision": ["computer vision", "vision par ordinateur"],
    "Generative AI": ["generative ai", "ia generative"],
    "LLM": ["llm", "large language model", "large language models"],

    # Frameworks and libraries
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi"],
    "React": ["react", "reactjs", "react.js"],
    "Angular": ["angular"],
    "Vue.js": ["vue.js", "vuejs"],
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
    "Laravel": ["laravel"],
    "Apache": ["apache http server", "apache"],

    # Databases
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "SQL Server": ["sql server", "microsoft sql server"],
    "MongoDB": ["mongodb", "mongo db"],
    "Oracle": ["oracle database", "oracle sql"],
    "Redis": ["redis"],
    "Elasticsearch": ["elasticsearch"],

    # Networking and cybersecurity
    "Cisco": ["cisco"],
    "IPv4": ["ipv4"],
    "IPv6": ["ipv6"],
    "Wi-Fi": ["wi-fi", "wifi"],
    "DNS": ["dns"],
    "DHCP": ["dhcp"],
    "FTP": ["ftp"],
    "Firewall": ["firewall", "pare-feu", "pare feu"],
    "VLAN": ["vlan"],
    "TCP/IP": ["tcp/ip", "tcp ip"],
    "Wireshark": ["wireshark"],
    "Cisco Packet Tracer": ["cisco packet tracer", "packet tracer"],
    "Network Security": ["network security", "securite reseau"],
    "Network Administration": [
        "network administration", "administration reseau"
    ],
    "Network Supervision": [
        "network supervision", "supervision reseau"
    ],
    "Endpoint Security": ["endpoint security", "securite des endpoints"],
    "HarfangLab": ["harfanglab"],
    "EndpointCentral": ["endpointcentral", "endpoint central"],

    # Cloud, DevOps and Big Data
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Git": ["git"],
    "GitHub": ["github"],
    "GitLab": ["gitlab"],
    "Linux": ["linux"],
    "Windows": ["windows"],
    "Azure": ["microsoft azure", "azure"],
    "AWS": ["amazon web services", "aws"],
    "Google Cloud": ["google cloud", "gcp"],
    "CI/CD": ["ci/cd", "continuous integration", "continuous delivery"],
    "Delta Lake": ["delta lake"],
    "MinIO": ["minio"],
    "Apache NiFi": ["apache nifi", "nifi"],
    "LAMP": ["lamp"],

    # BI and office tools
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Excel": ["microsoft excel", "excel"],
    "Microsoft Office": ["microsoft office", "office suite"],
    "Visio": ["visio"],

    # Development tools and concepts
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    ".NET": [".net", "dotnet"],
    "ASP.NET Core": ["asp.net core"],
    "REST API": ["rest api", "restful api", "api rest"],
    "Microservices": ["microservices", "architecture microservices"],
    "Visual Studio Code": ["visual studio code", "vs code", "vscode"],
    "JMerise": ["jmerise"],
    "SysML": ["sysml"],
    "UML": ["uml"],
    "Arduino": ["arduino"],
    "WSL": ["wsl"],

    # Soft skills: preserve the actual phrase in original extraction
    "Communication": ["communication", "communication skills"],
    "Leadership": ["leadership", "leadership skills"],
    "Teamwork": ["teamwork", "team work", "travail en equipe"],
    "Problem Solving": [
        "problem solving", "resolution de problemes"
    ],
    "Project Management": [
        "project management", "gestion de projet"
    ],
    "Time Management": ["time management", "gestion du temps"],
    "Adaptability": ["adaptability", "adaptabilite"],
    "Capacité relationnelle": [
        "capacite relationnelle", "capacites relationnelles",
        "bon relationnel"
    ],
    "Rigueur": ["rigueur"],
    "Autonomie": ["autonomie"],
    "Sens de l'organisation": [
        "sens de l'organisation", "sens de l organisation"
    ],
}


SKILL_CATEGORIES: Dict[str, List[str]] = {
    "programming_languages": [
        "Python", "Java", "JavaScript", "TypeScript", "C", "C++",
        "C/C++", "C#", "PHP", "R", "SQL",
    ],
    "data_ai": [
        "Machine Learning", "Deep Learning", "Artificial Intelligence",
        "Data Science", "Data Analysis", "Data Engineering",
        "Natural Language Processing", "Computer Vision",
        "Generative AI", "LLM",
    ],
    "frameworks": [
        "Django", "Flask", "FastAPI", "React", "Angular", "Vue.js",
        "Node.js", "TensorFlow", "PyTorch", "Scikit-learn", "Pandas",
        "NumPy", "Spark", "Hadoop", "Kafka", "Airflow", "LangChain",
        "Streamlit", "Laravel", "Apache",
    ],
    "databases": [
        "PostgreSQL", "MySQL", "SQL Server", "MongoDB",
        "Oracle", "Redis", "Elasticsearch",
    ],
    "networking_cybersecurity": [
        "Cisco", "IPv4", "IPv6", "Wi-Fi", "DNS", "DHCP", "FTP",
        "Firewall", "VLAN", "TCP/IP", "Wireshark",
        "Cisco Packet Tracer", "Network Security",
        "Network Administration", "Network Supervision",
        "Endpoint Security", "HarfangLab", "EndpointCentral",
    ],
    "cloud_devops_bigdata": [
        "Docker", "Kubernetes", "Git", "GitHub", "GitLab", "Linux",
        "Windows", "Azure", "AWS", "Google Cloud", "CI/CD",
        "Delta Lake", "MinIO", "Apache NiFi", "LAMP",
    ],
    "bi_tools": ["Power BI", "Tableau", "Excel", "Microsoft Office", "Visio"],
    "development_tools": [
        "HTML", "CSS", ".NET", "ASP.NET Core", "REST API",
        "Microservices", "Visual Studio Code", "JMerise",
        "SysML", "UML", "Arduino", "WSL",
    ],
    "soft_skills": [
        "Communication", "Leadership", "Teamwork", "Problem Solving",
        "Project Management", "Time Management", "Adaptability",
        "Capacité relationnelle", "Rigueur", "Autonomie",
        "Sens de l'organisation",
    ],
}


def _normalize_text(text: str) -> str:
    return normalize_for_matching(text)


def _term_pattern(term: str) -> re.Pattern:
    normalized_term = _normalize_text(term)
    escaped = re.escape(normalized_term).replace(r"\ ", r"\s+")
    return re.compile(
        rf"(?<![a-z0-9]){escaped}(?![a-z0-9])",
        flags=re.IGNORECASE,
    )


def _contains_term(text: str, term: str) -> bool:
    normalized_term = _normalize_text(term)
    if not normalized_term:
        return False
    return _term_pattern(term).search(text) is not None


def extract_skills(text: Optional[str]) -> List[str]:
    """
    Return canonical skill names for matching.
    This function remains compatible with the existing scoring module.
    """
    if not isinstance(text, str) or not text.strip():
        return []

    normalized_text = _normalize_text(text)
    found = []

    for skill, aliases in SKILL_TAXONOMY.items():
        if any(_contains_term(normalized_text, alias) for alias in aliases):
            found.append(skill)

    return found


def extract_skills_original(text: Optional[str]) -> List[str]:
    """
    Return expressions as they actually appear in the CV text.
    No synonym is substituted with a different displayed name.
    """
    if not isinstance(text, str) or not text.strip():
        return []

    normalized_text = _normalize_text(text)
    candidates = []

    for aliases in SKILL_TAXONOMY.values():
        for alias in aliases:
            pattern = _term_pattern(alias)

            for match in pattern.finditer(normalized_text):
                start, end = match.span()
                original_expression = text[start:end].strip()

                if original_expression:
                    candidates.append(
                        (start, end, original_expression)
                    )

    # Prefer the longest expression when matches overlap.
    candidates.sort(
        key=lambda item: (item[0], -(item[1] - item[0]))
    )

    selected = []
    last_end = -1

    for start, end, expression in candidates:
        if start < last_end:
            continue

        selected.append((start, expression))
        last_end = end

    # Keep first occurrence order; remove repeated expressions
    # without changing their original spelling.
    result = []
    seen = set()

    for _, expression in selected:
        key = _normalize_text(expression)
        if key not in seen:
            seen.add(key)
            result.append(expression)

    return result


def extract_skills_detailed(text: Optional[str]) -> Dict[str, List[str]]:
    skills = set(extract_skills(text))

    return {
        category: [
            skill for skill in category_skills if skill in skills
        ]
        for category, category_skills in SKILL_CATEGORIES.items()
    }


def count_skills(text: Optional[str]) -> int:
    return len(extract_skills(text))


def get_skill_statistics(text: Optional[str]) -> Dict[str, object]:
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
