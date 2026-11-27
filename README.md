python scripts/audit_datasets.py
python scripts/profile_jobs.py
python scripts/audit_locations.py
python scripts/profile_location_data.py
# Smart CV Analyzer

Plateforme intelligente d'analyse de CV et de recommandation d'offres d'emploi et de stages, avec une chaîne décisionnelle Big Data.

## Architecture
- `frontend/` : interface Streamlit candidat et administrateur
- `backend/` : API Django REST Framework, authentification et données opérationnelles
- `ml_package/` : package Python réutilisable pour extraction, NLP, matching et évaluation
- `bigdata/` : ingestion Kafka, traitements Spark, Delta Lake et orchestration Airflow
- `tests/` : tests automatisés
- `infra/` : fichiers d'infrastructure et conteneurs
- `monitoring/` : configuration de monitoring

## Démarrage progressif
1. Créer et activer un environnement Python.
2. Installer les dépendances nécessaires au module en cours.
3. Configurer PostgreSQL et les variables d'environnement.
4. Développer et tester chaque module progressivement.

Les fichiers `__init__.py` et certains modules sont des points de départ. Les intégrations (Kafka, Spark, Delta Lake, Airflow, OCR et authentification) seront implémentées et testées au fur et à mesure.

## Sources de données prévues
- Kaggle Resume Dataset (`amineipad/resumecv-dataset`)
- Kaggle Job Posting Data in Morocco (`techsalerator/job-posting-data-in-morocco`)

Vérifier les licences et les conditions d'utilisation avant toute redistribution des données.
