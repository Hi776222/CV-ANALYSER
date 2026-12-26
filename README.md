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


## 16. Gouvernance et sécurité des données

Une partie dédiée à la gouvernance des données a été intégrée au projet afin de structurer la traçabilité et les contrôles liés à leur utilisation.

La documentation associée est disponible dans :

```text
docs/DATA_GOVERNANCE.md
```

Les composants de gouvernance disposent de tests unitaires. La suite de tests exécutée a donné le résultat suivant :

```powershell
python -m unittest governance.tests.test_governance -v
```

**Résultat observé : 8 tests réussis sur 8.**

La compilation du module backend concerné a également été vérifiée.

Les limites suivantes doivent rester explicites :
- Les règles de rétention sont définies, mais la suppression automatique des données à l'expiration de leur durée de conservation reste à implémenter.
- Le contrôle d'accès basé sur les rôles (RBAC) doit encore être généralisé à l'ensemble des endpoints concernés.

## 17. Pipeline Streaming des offres d'emploi

Le traitement Streaming des offres d'emploi repose sur le flux suivant :

```text
Apache NiFi
    ↓
Apache Kafka
    ↓
Spark Structured Streaming
    ↓
Delta Lake
    ↓
Couches Bronze / Silver / Gold
```

Les traitements Streaming sont séparés en scripts dédiés :

- `kafka_to_bronze_streaming.py` : lecture des événements Kafka et ingestion dans Bronze.
- `streaming_bronze_to_silver.py` : nettoyage et préparation des données de Bronze vers Silver.
- `streaming_silver_to_gold.py` : préparation de la couche Gold à partir de Silver.

Les traitements utilisent des checkpoints Spark pour conserver leur état de progression et faciliter la reprise. Le stockage et les checkpoints Streaming sont distincts des données Batch : ils ne doivent pas être supprimés ou remplacés lors d'une relance du traitement Batch.

Un test du flux NiFi a confirmé la publication de **107 FlowFiles** par le processeur `PublishKafka_2_0`. Ce résultat correspond au nombre de FlowFiles publiés par NiFi lors du test ; il ne représente pas nécessairement le nombre de lignes finalement écrites dans Delta Lake.

Le fonctionnement Streaming doit être géré comme un processus continu indépendant. Il ne faut pas créer une tâche Airflow qui reste bloquée indéfiniment pour maintenir le flux actif.

## 18. Pipeline Batch des offres d'emploi

Le pipeline Batch des offres a été exécuté jusqu'à la couche Gold à partir des données Silver.

Scripts principaux :

- `bigdata/spark/jobs_batch_silver_to_gold.py`
- `bigdata/spark/jobs_batch_analytics_cube.py`
- `bigdata/quality/validate_batch_gold.py`

Résultats observés sur le jeu de données Batch :

| Indicateur | Résultat |
|---|---:|
| Offres traitées | 10 005 |
| Offres d'emploi | 9 420 |
| Offres de stage | 585 |
| Pays représentés | 3 |
| Catégories | 510 |
| Dates valides | 9 905 |
| Dates manquantes ou invalides | 100 |

Les tables Gold Batch comprennent :

| Table | Contenu |
|---|---|
| `overview` | Vue globale du marché |
| `by_country` | Répartition par pays |
| `by_category` | Répartition par catégorie |
| `by_seniority` | Répartition par niveau d'expérience |
| `by_language` | Répartition par langue |
| `by_month` | Évolution mensuelle |

Emplacement des données :

```text
data/lake/gold/jobs_batch/
```

Le cube analytique Spark SQL crée les vues suivantes :

- `vw_batch_job_market_overview`
- `vw_batch_offers_by_country`
- `vw_batch_top_categories`
- `vw_batch_offers_by_seniority`
- `vw_batch_offers_by_language`
- `vw_batch_monthly_trends`

**Résultat observé :** le script `jobs_batch_analytics_cube.py` s'est terminé avec le message `SUCCESS: Batch Spark SQL Analytics Cube validated.`

La validation du cube analytique Batch a donc été exécutée avec succès. Les avertissements de nettoyage de répertoires temporaires Spark observés à la fin de l'exécution n'ont pas empêché cette validation.

## 19. Classification des offres et suivi avec MLflow

Une expérience de classification des offres d'emploi a été suivie dans MLflow.

| Élément | Valeur |
|---|---|
| Expérience MLflow | `SMART_CV_ANALYZER_Offer_Classifier_v2` |
| Run | `Spark_MLlib_LogisticRegression` |
| Algorithme | Logistic Regression avec Spark MLlib |
| Variable cible | `offer_type` |
| Nombre de lignes | 10 005 |
| Entraînement | 8 082 lignes |
| Test | 1 923 lignes |

Le pipeline de préparation et de classification utilise notamment :

- `RegexTokenizer`
- `StopWordsRemover`
- `HashingTF`
- `IDF`
- `StringIndexer`
- `OneHotEncoder`
- `VectorAssembler`
- `LogisticRegression`

Résultats enregistrés lors de l'expérience :

| Classe | Précision | Rappel | F1-score |
|---|---:|---:|---:|
| Internship | 0,89 | 0,92 | 0,91 |
| Job | 0,99 | 0,99 | 0,99 |

L'accuracy globale observée est d'environ **0,99**.

Ces métriques concernent la classification du type d'offre (`Job` ou `Internship`). Elles ne doivent pas être confondues avec les performances du matching entre un CV et une offre.

## 20. Orchestration avec Apache Airflow

Le DAG principal utilisé pour l'orchestration est :

```text
smart_cv_analyzer_pipeline
```

Il est défini dans le dépôt d'orchestration :

```text
projetarchitecturedonnee/
└── airflow/
    └── dags/
        └── smart_cv_analyzer_pipeline.py
```

L'objectif est d'orchestrer les étapes Batch et les tâches compatibles avec une exécution planifiée. Les traitements Streaming continus restent indépendants et sont gérés par leurs propres processus et checkpoints.

**État des tests :** le DAG a été déclenché manuellement, mais des exécutions de test ont rencontré des échecs, notamment des tâches en état `upstream_failed` et des problèmes de heartbeat/arrêt du scheduler pendant l'exécution Spark. L'orchestration complète doit donc être considérée comme **en cours de stabilisation**, et non comme entièrement validée.

## 21. Monitoring et observabilité

Le projet dispose d'une infrastructure de monitoring basée sur Prometheus et Grafana dans le dépôt d'infrastructure.

Prometheus est utilisé pour collecter les métriques exposées par les services configurés. Lors des vérifications effectuées, le target Prometheus associé à NiFi a été observé à l'état `UP`.

Grafana sert à visualiser les métriques et les tableaux de bord provisionnés.

La vérification finale de l'ensemble des dashboards et de toutes les cibles de monitoring reste à effectuer dans l'environnement de démonstration. Le monitoring global ne doit donc pas être présenté comme entièrement validé sur la seule base du target NiFi.

## 22. Infrastructure Docker et dépôts

L'infrastructure Big Data/MLOps est maintenue dans le dépôt séparé :

```text
projetarchitecturedonnee/
└── docker-compose.yml
```

Le fichier Compose fourni pour cette infrastructure définit notamment les services suivants :

| Service | Rôle |
|---|---|
| Zookeeper | Coordination utilisée par Kafka |
| Kafka | Transport des événements |
| MinIO | Stockage objet |
| PostgreSQL | Base de métadonnées Airflow |
| Airflow Init | Initialisation de la base et du compte Airflow |
| Airflow Webserver | Interface web Airflow |
| Airflow Scheduler | Planification et exécution des DAGs |

Ports exposés par cette configuration :

| Service | Port |
|---|---:|
| Kafka | `9092` |
| MinIO API | `9000` |
| MinIO Console | `9001` |
| PostgreSQL | `5432` |
| Airflow Webserver | `8081` |

**Important :** le `docker-compose.yml` de `projetarchitecturedonnee` est distinct du fichier Compose éventuel du dépôt `Smart_CV_Analyzer`. La version décrite ici ne définit pas à elle seule tous les services de l'architecture : NiFi, MLflow, Prometheus et Grafana ne figurent pas dans le contenu Compose présenté dans cette documentation. Ils doivent être documentés à partir de leurs fichiers de déploiement réels.

Pour démarrer les services définis dans ce Compose, se placer dans le dépôt `projetarchitecturedonnee`, puis exécuter :

```powershell
docker compose up -d
docker compose ps
```

Ne pas supprimer les volumes Docker, les données Delta Lake ou les checkpoints Streaming lors de la préparation ou de la relance de l'environnement.

## 23. Données de démonstration et reproductibilité

Les jeux de données réels utilisés dans les expérimentations comprennent notamment les CV et les offres d'emploi décrits dans les sections précédentes. Les données contenant des informations personnelles ou soumises à des restrictions de licence ne doivent pas être publiées sans autorisation.

Pour faciliter la découverte du projet et permettre une première lecture de la structure des offres, un petit jeu de données **synthétique** est proposé dans le dépôt :

```text
data/
└── sample/
    └── jobs_sample.csv
```

Ce fichier contient quelques offres fictives (sans données personnelles ni informations issues d'annonces réelles). Il sert d'exemple de documentation et de démonstration :

```csv
job_id,title,company,location,country,category,seniority,language,offer_type,posted_date,skills,description
JOB001,Data Engineer,Atlas Tech,Casablanca,Morocco,Data Engineering,Junior,fr,Job,2026-01-15,"Python;SQL;Spark;Kafka","Développer des pipelines de données et traiter des flux avec Spark et Kafka."
JOB002,Data Scientist,Digital Lab,Rabat,Morocco,Data Science,Junior,fr,Job,2026-01-18,"Python;Machine Learning;Pandas;Scikit-learn","Construire des modèles de machine learning et analyser des données."
JOB003,Backend Developer,WebNova,Casablanca,Morocco,Software Engineering,Mid,fr,Job,2026-01-20,"Python;Django;PostgreSQL;REST API","Développer et maintenir des API backend avec Django et PostgreSQL."
JOB004,AI Intern,FutureAI,Rabat,Morocco,Artificial Intelligence,Internship,fr,Internship,2026-01-22,"Python;NLP;Transformers","Participer à un projet de traitement automatique du langage naturel."
JOB005,Data Analyst,North Analytics,Paris,France,Data Analytics,Junior,en,Job,2026-01-25,"SQL;Power BI;Excel;Python","Créer des tableaux de bord et analyser les indicateurs métier."
JOB006,Cloud Engineer,CloudWorks,Montreal,Canada,Cloud Computing,Mid,en,Job,2026-01-28,"Docker;Kubernetes;AWS;Linux","Automatiser le déploiement et l'exploitation des services cloud."
JOB007,Software Engineering Intern,CodeStart,Casablanca,Morocco,Software Engineering,Internship,fr,Internship,2026-02-01,"Java;Git;REST API;SQL","Contribuer au développement et aux tests d'une application web."
JOB008,Machine Learning Engineer,AI Factory,Paris,France,Machine Learning,Senior,en,Job,2026-02-04,"Python;PyTorch;MLflow;Docker","Industrialiser des modèles de machine learning."
JOB009,BI Analyst,Market Insights,Rabat,Morocco,Business Intelligence,Mid,fr,Job,2026-02-08,"SQL;Power BI;Data Modeling","Préparer des analyses et des rapports décisionnels."
JOB010,DevOps Intern,OpsLab,Montreal,Canada,DevOps,Internship,en,Internship,2026-02-12,"Linux;Docker;CI/CD;Git","Aider à automatiser les pipelines d'intégration et de déploiement."
```

**Important :** cet exemple utilise un schéma simplifié de 12 colonnes pour illustrer le format CSV. Il ne prétend pas reproduire à l'identique le schéma complet de 22 colonnes de la table Silver du projet. Avant de l'utiliser comme entrée réelle des jobs Batch ou Streaming, il faut vérifier les colonnes attendues par le script d'ingestion et adapter le CSV en conséquence. Il ne remplace donc pas les datasets historiques utilisés pour les résultats expérimentaux (10 005 offres).

Les données volumineuses et les sorties calculées (fichiers Parquet, tables Delta, checkpoints, environnements virtuels, secrets et volumes Docker) ne doivent pas être ajoutées telles quelles au dépôt Git. Les CV réels et toute donnée personnelle doivent rester exclus du dataset public, sauf autorisation explicite et conformité aux licences applicables.

## 24. État d'avancement complémentaire

| Composant | État constaté |
|---|---|
| CV Batch Bronze / Silver / Gold | Réalisé et validé |
| CV Data Quality | Validé |
| Offres Batch Silver → Gold | Exécuté |
| Offres Batch Spark SQL Analytics Cube | Exécuté et validé |
| Validation Batch Gold | Script exécuté ; cube analytique validé |
| NiFi → Kafka | Publication de 107 FlowFiles observée lors du test |
| Streaming Spark et checkpoints | Scripts et mécanismes de checkpoint présents ; validation complète de bout en bout à documenter |
| Gouvernance | Documentation et tests unitaires présents |
| Tests de gouvernance | 8/8 réussis |
| Rétention automatique | À implémenter |
| RBAC sur tous les endpoints | À finaliser |
| Classification des offres avec Spark MLlib | Expérience exécutée et suivie dans MLflow |
| Airflow `smart_cv_analyzer_pipeline` | Tests effectués ; stabilisation à poursuivre |
| Prometheus / NiFi | Target NiFi observé `UP` |
| Dashboards Grafana | Vérification complète à poursuivre |
| Backend / Frontend | Développés ; intégration globale à poursuivre selon les modules |


---

**SMART CV ANALYZER - Projet Big Data, AI & Data Engineering**
