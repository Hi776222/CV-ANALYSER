# Data Governance – Smart CV Analyzer

## 1. Objectif
Mettre en place un cadre de gouvernance pour protéger les données et assurer leur traçabilité.

## 2. Catalogue des données
Le catalogue est défini dans `governance/catalog/datasets_catalog.yaml`.
Le dictionnaire des données est dans `governance/catalog/data_dictionary.yaml`.

## 3. Classification
Les données sont classifiées selon leur sensibilité :
PUBLIC, INTERNAL, CONFIDENTIAL, PERSONAL_DATA et SENSITIVE.

## 4. Sécurité et contrôle d'accès
Les rôles et permissions cibles sont définis dans :
- `governance/security/roles.yaml`
- `governance/security/access_policy.yaml`

Les nouveaux comptes reçoivent le rôle Django `candidate`.
L'application des permissions spécifiques à chaque rôle reste à compléter.

## 5. Audit
Le module `governance/audit/audit_logger.py` enregistre les événements de sécurité au format JSONL.
Les événements ne doivent pas contenir de mots de passe, tokens ou contenu des CV.

## 6. Protection des données
Le module `pseudonymization.py` utilise HMAC-SHA256.
Le registre des demandes RGPD est défini dans `data_subject_requests.py`.
Les demandes sont enregistrées pour examen : aucune suppression automatique n'est exécutée.

## 7. Conservation et conformité
La politique de conservation est définie dans `retention_policy.yaml`.
Les durées restent à valider juridiquement.
Cette implémentation constitue un prototype technique et ne certifie pas la conformité RGPD ou à la loi marocaine 09-08.

## 8. Tests
Tests automatisés : `python -m unittest governance.tests.test_governance -v`

## 9. Périmètre
Les composants existants NiFi, Kafka, Spark, Delta Lake, Airflow et MLflow sont conservés.
Aucune suppression des données ni des checkpoints streaming n'est prévue par ce module.
