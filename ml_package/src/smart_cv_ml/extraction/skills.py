import re
from typing import Dict, List, Optional

from smart_cv_ml.preprocessing.text import normalize_for_matching


def _entries(block: str) -> Dict[str, List[str]]:
    """Une ligne par compétence : Nom=alias1|alias2"""
    result = {}
    for line in block.strip().splitlines():
        name, aliases = line.strip().split("=", 1)
        result[name] = aliases.split("|")
    return result


_BLOCKS = {
    "programming_languages": """
Python=python
Java=java
JavaScript=javascript|js
TypeScript=typescript
C=langage c|language c|programmation c
C++=c++|cpp
C/C++=c/c++
C#=c#|c sharp
PHP=php
R=r programming|langage r
SQL=sql|structured query language
""",
    "data_ai": """
Machine Learning=machine learning|apprentissage automatique
Deep Learning=deep learning|apprentissage profond
Artificial Intelligence=artificial intelligence|intelligence artificielle
Data Science=data science|science des donnees
Data Analysis=data analysis|analyse de donnees|analyse des donnees
Data Engineering=data engineering|ingenierie des donnees
Natural Language Processing=natural language processing|nlp|traitement du langage naturel
Computer Vision=computer vision|vision par ordinateur
Generative AI=generative ai|ia generative
LLM=llm|large language model|large language models
""",
    "frameworks": """
Django=django
Flask=flask
FastAPI=fastapi
React=react|reactjs|react.js
Angular=angular
Vue.js=vue.js|vuejs
Node.js=node.js|nodejs
TensorFlow=tensorflow
PyTorch=pytorch
Scikit-learn=scikit-learn|sklearn
Pandas=pandas
NumPy=numpy
Spark=apache spark|pyspark|spark
Hadoop=hadoop
Kafka=apache kafka|kafka
Airflow=apache airflow|airflow
LangChain=langchain
Streamlit=streamlit
Laravel=laravel
Apache=apache http server|apache
""",
    "databases": """
PostgreSQL=postgresql|postgres
MySQL=mysql
SQL Server=sql server|microsoft sql server
MongoDB=mongodb|mongo db
Oracle=oracle database|oracle sql
Redis=redis
Elasticsearch=elasticsearch
""",
    "networking_cybersecurity": """
Cisco=cisco
IPv4=ipv4
IPv6=ipv6
Wi-Fi=wi-fi|wifi
DNS=dns
DHCP=dhcp
FTP=ftp
Firewall=firewall|pare-feu|pare feu
VLAN=vlan
TCP/IP=tcp/ip|tcp ip
Wireshark=wireshark
Cisco Packet Tracer=cisco packet tracer|packet tracer
Network Security=network security|securite reseau
Network Administration=network administration|administration reseau
Network Supervision=network supervision|supervision reseau
Endpoint Security=endpoint security|securite des endpoints
HarfangLab=harfanglab
EndpointCentral=endpointcentral|endpoint central
""",
    "cloud_devops_bigdata": """
Docker=docker
Kubernetes=kubernetes|k8s
Git=git
GitHub=github
GitLab=gitlab
Linux=linux
Windows=windows
Azure=microsoft azure|azure
AWS=amazon web services|aws
Google Cloud=google cloud|gcp
CI/CD=ci/cd|continuous integration|continuous delivery
Delta Lake=delta lake
MinIO=minio
Apache NiFi=apache nifi|nifi
LAMP=lamp
""",
    "bi_tools": """
Power BI=power bi|powerbi
Tableau=tableau
Excel=microsoft excel|excel
Word=microsoft word|word
PowerPoint=microsoft powerpoint|powerpoint
Microsoft Office=microsoft office|office suite
Visio=visio
""",
    "development_tools": """
HTML=html|html5
CSS=css|css3
.NET=.net|dotnet
ASP.NET Core=asp.net core
REST API=rest api|restful api|api rest
Microservices=microservices|architecture microservices
Visual Studio Code=visual studio code|vs code|vscode
JMerise=jmerise
SysML=sysml
UML=uml
Arduino=arduino
WSL=wsl
""",
    "chimie_laboratoire": """
Analyse chimique=techniques d'analyse chimique|analyse chimique
Analyses physico-chimiques=analyses physico-chimiques|analyse physico-chimique
Titrage=titrage
Dosage=dosage
Spectrophotométrie=spectrophotometrie
Chromatographie=chromatographie
Travail en laboratoire=travail en laboratoire|manipulations en laboratoire
Préparation des solutions=preparation des solutions
Appareils de laboratoire=appareils de laboratoire
pH-mètre=ph-metre
Spectrophotomètre=spectrophotometre
Balance=balance
Caractérisation des matériaux=caracterisation de materiaux|caracterisation des materiaux|techniques de caracterisation
Contrôle qualité=controle qualite
Hygiène et sécurité=hygiene et de securite|hygiene et securite|regles de securite
ChemDraw=chemdraw
Rédaction de rapports=redaction de rapports
""",
    "soft_skills": """
Communication=communication|communication skills
Leadership=leadership|leadership skills
Teamwork=teamwork|team work|travail en equipe|travail d'equipe
Problem Solving=problem solving|resolution de problemes
Project Management=project management|gestion de projet
Time Management=time management|gestion du temps
Adaptability=adaptability|adaptabilite|capacite d'adaptation
Capacité relationnelle=capacite relationnelle|capacites relationnelles|bon relationnel
Rigueur=rigueur|rigoureux|rigoureuse
Autonomie=autonomie|autonome
Sens de l'organisation=sens de l'organisation
Sérieux=serieux|serieuse
Motivation=motive|motivee
Ponctualité=ponctuel|ponctuelle
Dynamisme=dynamique
""",
    "langues": """
Français=francais
Arabe=arabe
Anglais=anglais
""",
}

SKILL_TAXONOMY: Dict[str, List[str]] = {}
SKILL_CATEGORIES: Dict[str, List[str]] = {}

for _category, _block in _BLOCKS.items():
    _skills = _entries(_block)
    SKILL_TAXONOMY.update(_skills)
    SKILL_CATEGORIES[_category] = list(_skills)


def _normalize_text(text: str) -> str:
    return normalize_for_matching(text)


def _term_pattern(term: str) -> re.Pattern:
    # Accepte espaces, retours à la ligne et apostrophes (' ou ’)
    parts = re.split(r"[\s'’]+", _normalize_text(term))
    escaped = r"[\s'’]+".join(re.escape(part) for part in parts)
    return re.compile(
        rf"(?<![a-z0-9]){escaped}(?![a-z0-9])",
        flags=re.IGNORECASE,
    )


def _contains_term(text: str, term: str) -> bool:
    if not _normalize_text(term):
        return False
    return _term_pattern(term).search(text) is not None


def extract_skills(text: Optional[str]) -> List[str]:
    """Noms canoniques, utilisés par le scoring."""
    if not isinstance(text, str) or not text.strip():
        return []

    normalized_text = _normalize_text(text)

    return [
        skill
        for skill, aliases in SKILL_TAXONOMY.items()
        if any(_contains_term(normalized_text, alias) for alias in aliases)
    ]


def extract_skills_original(text: Optional[str]) -> List[str]:
    """Expressions telles qu'elles apparaissent dans le CV."""
    if not isinstance(text, str) or not text.strip():
        return []

    normalized_text = _normalize_text(text)
    candidates = []

    for aliases in SKILL_TAXONOMY.values():
        for alias in aliases:
            for match in _term_pattern(alias).finditer(normalized_text):
                start, end = match.span()
                expression = " ".join(text[start:end].split())
                if expression:
                    candidates.append((start, end, expression))

    # En cas de chevauchement, garder l'expression la plus longue
    candidates.sort(key=lambda item: (item[0], -(item[1] - item[0])))

    result, seen, last_end = [], set(), -1

    for start, end, expression in candidates:
        if start < last_end:
            continue
        last_end = end
        key = _normalize_text(expression)
        if key not in seen:
            seen.add(key)
            result.append(expression)

    return result


def extract_skills_detailed(text: Optional[str]) -> Dict[str, List[str]]:
    skills = set(extract_skills(text))
    return {
        category: [skill for skill in names if skill in skills]
        for category, names in SKILL_CATEGORIES.items()
    }


def count_skills(text: Optional[str]) -> int:
    return len(extract_skills(text))


def get_skill_statistics(text: Optional[str]) -> Dict[str, object]:
    detailed = extract_skills_detailed(text)
    skills = extract_skills(text)
    return {
        "total_skills": len(skills),
        "skills": skills,
        "categories": detailed,
        "category_counts": {c: len(s) for c, s in detailed.items()},
    }