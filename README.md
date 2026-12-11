# SMART CV ANALYZER

Plateforme intelligente d'analyse de CV, d'extraction de compétences et de recommandation d'offres d'emploi et de stages. Le projet s'appuie sur une architecture Big Data Lambda combinant des traitements Batch et Streaming.

**Projet de fin d'études - Big Data / AI & Data Engineering**

## 1. Objectifs du projet

- Importer et analyser des CV réels (PDF et images).
- Extraire les informations et les compétences des candidats.
- Nettoyer, transformer et contrôler la qualité des données.
- Collecter et analyser des offres d'emploi et de stages.
- Calculer un score de correspondance entre un CV et une offre.
- Recommander des opportunités professionnelles, avec priorité au marché marocain.
- Fournir des analyses décisionnelles et des statistiques.

## 2. Architecture globale

Le projet suit une **architecture Lambda**, avec deux chemins de traitement distincts :

### 2.1 Batch Layer

Le Batch Layer traite les données historiques et les volumes de données existants.

- Chargement des CV historiques.
- Prétraitement et nettoyage des textes.
- Extraction des compétences.
- Traitements Spark Batch.
- Stockage dans Delta Lake : Bronze, Silver et Gold.
- Production de tables analytiques.

### 2.2 Speed Layer (Streaming)

Le Streaming Layer permet l'ingestion et le traitement continu des nouvelles données.

Technologies utilisées :
- Apache NiFi : ingestion et transfert des données.
- Apache Kafka : transport des événements.
- Spark Structured Streaming : traitement des flux.
- Delta Lake : stockage des données dans la couche Bronze.

Le flux Streaming des offres d'emploi est séparé du traitement Batch des CV historiques.

### 2.3 Serving Layer

Les données préparées dans les couches analytiques alimentent les traitements SQL, les analyses, le matching et les futures interfaces applicatives.

## 3. Technologies utilisées

| Domaine | Technologies |
|---|---|
| Langage | Python 3.11 |
| Ingestion | Apache NiFi |
| Messaging | Apache Kafka |
| Traitement Batch | Apache Spark |
| Traitement Streaming | Spark Structured Streaming |
| Data Lake | Delta Lake |
| Data Quality | Great Expectations |
| Analytics | Spark SQL |
| Machine Learning | Python, NLP |
| Backend | Django REST Framework |
| Base de données | PostgreSQL |
| Frontend | Streamlit |
| Conteneurisation | Docker |
| Tests | Pytest |

## 4. Structure du projet

```text
Smart_CV_Analyzer/
│
├── backend/                 # API Django REST Framework
├── frontend/                # Interface utilisateur Streamlit
├── ml_package/              # Extraction, NLP et matching
├── bigdata/
│   ├── spark/               # Jobs Spark Batch et Streaming
│   ├── quality/             # Validations Great Expectations
│   └── ...
├── data/
│   ├── raw/                 # Données sources
│   ├── processed/           # Données préparées
│   └── lake/
│       ├── bronze/
│       ├── silver/
│       └── gold/
├── infra/                   # Infrastructure
├── monitoring/              # Monitoring
├── scripts/                 # Scripts d'audit et de préparation
├── tests/                   # Tests automatisés
├── compose.yaml
├── pyproject.toml
└── README.md
```

## 5. Pipeline des CV - Batch Processing

Le traitement des CV historiques est organisé en trois couches.

### Bronze Layer

- Source : 100 CV réels.
- Formats : PDF et JPG.
- Ingestion historique avec Spark Batch.
- Stockage Delta Lake dans `data/lake/bronze/cvs`.
- Identifiants contrôlés et absence de doublons.

### Silver Layer

- Nettoyage et normalisation des textes extraits.
- Vérification des données.
- Extraction des compétences avec le package ML.
- Enrichissement des CV.
- Stockage dans :
  - `data/lake/silver/cvs`
  - `data/lake/silver/cvs_enriched`

### Gold Layer

Quatre tables analytiques sont produites :

| Table | Description |
|---|---|
| `cv_overview` | Indicateurs globaux des CV |
| `cv_skills` | Statistiques par compétence |
| `cv_by_format` | Répartition par format |
| `cv_skill_distribution` | Distribution du nombre de compétences |

Emplacement : `data/lake/gold/`.

## 6. Résultats du traitement des CV

Résultats obtenus sur le jeu de données de 100 CV :

| Indicateur | Résultat |
|---|---:|
| CV traités | 100 |
| PDF | 66 |
| JPG | 34 |
| CV avec compétences détectées | 93 |
| CV sans compétences détectées | 7 |
| Compétences détectées | 759 |
| Compétences uniques | 64 |
| Moyenne de compétences par CV | 7,59 |

Exemples de compétences fréquemment détectées :
- Python
- Linux
- Communication
- Artificial Intelligence
- Java
- SQL
- Docker

## 7. Pipeline des offres d'emploi

Les données d'offres d'emploi sont préparées et traitées à travers les couches Delta Lake.

### Bronze
Ingestion des données provenant du flux Kafka et stockage des événements dans Delta Lake.

### Silver
Nettoyage, normalisation et validation des offres.

### Gold
Production de tables analytiques :
- `job_market_overview`
- `job_market_by_country`
- `job_market_by_category`
- `job_market_by_seniority`
- `job_market_by_language`
- `job_market_by_month`

Le jeu de données nettoyé contient 10 005 offres.

## 8. Data Quality - Great Expectations

Great Expectations est utilisé pour vérifier la qualité des données.

### Validation des offres
- Validation de la couche Silver.
- Validation des tables Gold.
- Contrôle des valeurs nulles, des doublons et des agrégations.

### Validation des CV
- Script : `bigdata/quality/validate_cv_silver.py`
- Script : `bigdata/quality/validate_cv_gold.py`

Derniers résultats obtenus :

| Couche | Tables validées | Business checks |
|---|---:|---:|
| CV Silver | 2/2 | 5/5 |
| CV Gold | 4/4 | 15/15 |

**Résultat global CV Gold : SUCCESS**

Les validations vérifient notamment les volumes, les identifiants, les compétences, les distributions et les pourcentages.

## 9. Analytics et SQL Cube

Les analyses décisionnelles des offres sont réalisées avec Spark SQL.

Les analyses CV sont produites à partir des tables Gold et comprennent :
- Vue globale des CV.
- Statistiques des compétences.
- Répartition par format.
- Distribution des compétences par candidat.

Scripts principaux :
- `bigdata/spark/analytics_cube.py`
- `bigdata/spark/cv_analytics_cube.py`

## 10. Machine Learning

Le package `ml_package/` contient les composants réutilisables :

- Extraction du texte des CV.
- Extraction des compétences.
- Prétraitement et normalisation du texte.
- Calcul du score de correspondance.
- Évaluation des résultats.

Le matching prend en compte plusieurs critères :
- Compétences.
- Similarité textuelle.
- Expérience.
- Localisation.

Les composants ML sont testés avec Pytest.

## 11. Backend et API

Le backend repose sur Django REST Framework et PostgreSQL.

Principaux domaines fonctionnels :
- Authentification.
- Gestion des CV.
- Consultation des offres.
- Matching CV/offres.
- Gestion des candidatures.

Préfixe API : `/api/v1/`

Les intégrations complètes entre l'API, le pipeline Big Data et l'interface utilisateur restent en cours de développement.

## 12. Installation et environnement

Version Python recommandée : 3.11.

Activation de l'environnement virtuel sous Windows PowerShell :

```powershell
.\.venv\Scripts\Activate.ps1
```

Configuration du package ML :

```powershell
$env:PYTHONPATH = "$PWD\ml_package\src"
```

Vérification des tests ML :

```powershell
python -m pytest .\tests\ml -v
```

## 13. Commandes de validation CV

Validation de la couche Silver :

```powershell
python .\bigdata\quality\validate_cv_silver.py
```

Validation de la couche Gold :

```powershell
python .\bigdata\quality\validate_cv_gold.py
```

Ces scripts lisent les tables Delta existantes et exécutent les contrôles de qualité.

## 14. État d'avancement

| Module | État |
|---|---|
| Préparation des données CV | Réalisé |
| CV Batch Bronze | Réalisé et validé |
| CV Silver et enrichissement | Réalisé et validé |
| CV Gold Analytics | Réalisé et validé |
| CV Data Quality | Validé |
| Jobs Batch Processing | Réalisé et validé |
| Jobs Kafka / Streaming | Implémenté et testé |
| NiFi | Flux initial configuré, travaux restants |
| ML Package | Composants développés et tests réalisés |
| Backend API | Développé, intégration à poursuivre |
| Frontend | Prototype, intégration à poursuivre |
| Orchestration Airflow | À finaliser |
| Monitoring | À finaliser |

## 15. Remarque sur les données

Les données sources peuvent provenir de jeux de données publics ou de CV collectés pour le projet.

Les données personnelles doivent être protégées. Les licences et conditions d'utilisation des jeux de données doivent être respectées avant toute redistribution.

---

**SMART CV ANALYZER - Projet Big Data, AI & Data Engineering**
