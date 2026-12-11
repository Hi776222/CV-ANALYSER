
import json

from .cv_analyzer import analyze_cv_against_job
from .llm_client import generate_json_advice


SYSTEM_PROMPT = """
Tu es un conseiller expert en optimisation de CV et recrutement.

Tu dois comparer le CV avec l'offre d'emploi et produire des conseils
professionnels, précis et honnêtes.

REGLES IMPORTANTES :
- N'invente jamais une compétence, une expérience, un diplôme ou un projet.
- Ne conseille jamais de prétendre posséder une compétence absente du CV.
- Les compétences absentes doivent être présentées comme des compétences
  à vérifier ou à apprendre, pas comme des compétences à ajouter directement.
- Propose de mettre en valeur uniquement les expériences réellement présentes.
- Si une information manque, indique clairement qu'elle est inconnue.
- Ne recommande pas de supprimer une expérience importante sans justification.
- Réponds dans la langue demandée.
- Retourne uniquement un objet JSON valide.
"""


def generate_cv_recommendations(
    cv_text: str,
    job_description: str,
    language: str = "French",
    cv_skills: list[str] | None = None,
    job_skills: list[str] | None = None,
) -> dict:
    """
    Génère des recommandations personnalisées pour un CV
    par rapport à une offre d'emploi.
    """

    local_analysis = analyze_cv_against_job(
        cv_text=cv_text,
        job_description=job_description,
        cv_skills=cv_skills,
        job_skills=job_skills,
    )

    user_prompt = f"""
Langue de réponse : {language}

ANALYSE LOCALE :
{json.dumps(local_analysis, ensure_ascii=False, indent=2)}

CONTENU DU CV :
{cv_text[:14000]}

DESCRIPTION DE L'OFFRE :
{job_description[:10000]}

Produis un JSON avec exactement les clés suivantes :

{{
  "summary": "Résumé général de l'adéquation du CV avec l'offre",
  "skills_to_highlight": [
    "Compétences déjà présentes dans le CV à mettre en valeur"
  ],
  "skills_to_verify_or_learn": [
    "Compétences demandées mais non détectées dans le CV"
  ],
  "experiences_to_highlight": [
    "Expériences ou projets réellement présents à valoriser"
  ],
  "sections_to_improve": [
    {{
      "section": "Nom de la section",
      "advice": "Conseil concret"
    }}
  ],
  "content_to_shorten": [
    "Informations éventuellement trop longues ou peu pertinentes"
  ],
  "rewrite_examples": [
    {{
      "original": "Texte original réellement présent dans le CV",
      "suggestion": "Proposition de reformulation fidèle",
      "reason": "Pourquoi cette reformulation est meilleure"
    }}
  ],
  "action_plan": [
    "Action concrète à réaliser"
  ]
}}

Si tu ne trouves pas d'exemple réel à reformuler, retourne une liste vide.
Ne crée aucune information personnelle ou professionnelle.
"""

    ai_advice = generate_json_advice(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )

    return {
        "local_analysis": local_analysis,
        "ai_recommendations": ai_advice,
        "language": language,
        "status": "success",
    }
