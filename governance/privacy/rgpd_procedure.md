# Procédure de protection des données personnelles
## Smart CV Analyzer

### 1. Objectif
Définir les mesures organisationnelles et techniques pour protéger
les données personnelles des candidats et encadrer leur traitement.

### 2. Classification des données
- CV bruts : PERSONAL_DATA
- Profils candidats : PERSONAL_DATA
- Embeddings CV : CONFIDENTIAL
- Analytics CV agrégées : CONFIDENTIAL
- Données du marché de l'emploi : INTERNAL
- Secrets et credentials : SENSITIVE

La classification est définie dans `data_classification.yaml`.

### 3. Contrôle des accès
Le projet utilise une approche RBAC (Role-Based Access Control).
Les permissions sont limitées selon le rôle de l'utilisateur.
Les endpoints CV, candidatures et matching appliquent un contrôle
d'accès et conservent le filtrage des données par propriétaire.

Les rôles non autorisés sont refusés par défaut sur ces endpoints.

### 4. Droits des personnes concernées
Le registre permet d'enregistrer les demandes suivantes :
- Access : demande d'accès aux données.
- Rectification : demande de correction.
- Deletion : demande d'effacement.
- Objection : opposition au traitement.

Chaque demande est enregistrée avec une référence pseudonymisée.
Son statut initial est `RECEIVED_PENDING_REVIEW`.
Aucune suppression ou modification automatique n'est exécutée.

### 5. Traitement des demandes
1. Recevoir la demande.
2. Vérifier l'identité et l'autorisation du demandeur.
3. Enregistrer la demande dans le registre.
4. Faire examiner la demande par une personne autorisée.
5. Vérifier les obligations légales et les éventuelles exceptions.
6. Approuver ou refuser la demande et documenter la décision.
7. Exécuter l'action uniquement après autorisation.
8. Conserver une trace d'audit de la décision.

### 6. Conservation et suppression
Les durées de conservation sont définies dans
`retention_policy.yaml`.

Les durées restent `PENDING_LEGAL_VALIDATION`.
Aucune suppression automatique n'est activée.

Après validation des durées, la procédure de suppression devra
couvrir les données sources, fichiers CV, embeddings, données dérivées
et sauvegardes selon leur cycle de vie.

### 7. Pseudonymisation
Le module `pseudonymization.py` utilise HMAC-SHA256.
La clé doit être stockée dans une variable d'environnement sécurisée.
Les données pseudonymisées restent potentiellement des données
personnelles si une réidentification est possible.

### 8. Audit et traçabilité
Les événements de sécurité sont enregistrés dans un journal JSONL.
Les événements incluent notamment les accès autorisés/refusés,
les connexions et les demandes de suppression.

Les mots de passe, tokens et contenus des CV ne doivent pas être
enregistrés dans les journaux.

### 9. Traitement par des services externes
L'envoi d'un CV vers un service d'IA externe nécessite
un consentement explicite dans le flux concerné.
Les secrets d'application doivent rester hors du code source.

### 10. Cadre juridique et limites
Le projet prend en considération la loi marocaine 09-08,
les exigences applicables de la CNDP et les principes RGPD
lorsqu'ils sont applicables.

La conformité juridique finale nécessite une validation par
le responsable du traitement et un examen juridique adapté.
Ce prototype technique ne constitue pas une certification RGPD.
