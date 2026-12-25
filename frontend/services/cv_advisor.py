import json
import os
import re
from io import BytesIO

import requests
import streamlit as st
from docx import Document
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / "backend" / ".env")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

SECTIONS = {
    "points_forts": "✅ Vos points forts",
    "ameliorer_cv": "✏️ À améliorer dans votre CV",
    "competences_a_travailler": "📚 Compétences à travailler",
    "plan_action": "🎯 Plan d'action",
}

PROMPT = """Tu es un conseiller en recrutement. Analyse le CV pour le poste visé,
quel que soit le domaine. Réponds en français, uniquement en JSON, avec les clés
"points_forts", "ameliorer_cv", "competences_a_travailler", "plan_action".
Chaque clé contient 3 à 5 phrases courtes et concrètes sous forme de liste.
Base-toi seulement sur le CV. N'invente aucune expérience ni diplôme.
Pour chaque amélioration, cite la partie du CV concernée et dis quoi changer.Ne demande jamais de modifier la ville, le pays ou les coordonnées pour
correspondre à l'offre. Distingue ce que le CV prouve de ce qui reste à
apprendre. Ne propose un chiffre que si le candidat l'a réellement mesuré.
Signale aussi les dates, les niveaux de langue et les liens manquants."""


def _hide_contacts(text):
    text = re.sub(r"\S+@\S+", "[email]", text)
    return re.sub(r"\+?\d[\d .-]{7,}\d", "[téléphone]", text)


def get_advice(cv_text, target):
    response = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
            json={
                "model": MODEL,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": f"Poste visé : {target}\n\nCV :\n{_hide_contacts(cv_text)}"},
                ],
            },
            timeout=300,
    )
    response.raise_for_status()
    return json.loads(response.json()["choices"][0]["message"]["content"])


def show_offer_advice(cv_result, item, index, consent):
    """Bouton IA sous une offre : comment adapter le CV à cette offre."""
    key = f'advice_{cv_result.get("id")}_{item.get("job_id") or index}'

    if st.button("✨ Améliorer mon CV pour cette offre", key=f"btn_{key}",
                 use_container_width=True, disabled=not consent):
        offer = f'{item.get("job_title", "")}\n{(item.get("description") or "")[:3000]}'
        try:
            with st.spinner("Analyse de votre CV pour cette offre..."):
                st.session_state[key] = get_advice(cv_result.get("extracted_text") or "", offer)
        except (requests.RequestException, ValueError, KeyError):
            st.error("Conseiller indisponible. Vérifiez la clé GROQ_API_KEY et réessayez.")

    advice = st.session_state.get(key)
    if advice:
        with st.expander("Conseils pour cette offre", expanded=True):
            for name, title in SECTIONS.items():
                lines = advice.get(name) or []
                if isinstance(lines, str):
                    lines = [lines]
                if lines:
                    st.markdown(f"**{title}**")
                    for line in lines:
                        st.write(f"• {line}")
            st.caption("Conseils générés par une IA : vérifiez-les avant de modifier votre CV.")


ADAPT_PROMPT = """Tu réécris un CV pour l'adapter à une offre d'emploi.
Règle absolue : n'ajoute aucune compétence, expérience, diplôme, date ou chiffre absent du CV.
Tu peux reformuler, corriger, réorganiser et mettre en avant ce qui correspond à l'offre.
Une compétence demandée par l'offre mais absente du CV ne doit pas apparaître.
Réponds en JSON : {"cv": "..."}. Dans ce texte : "# " pour le nom et le titre,
"## " pour chaque section, "- " pour les puces. N'écris ni email ni téléphone."""


def adapt_cv(cv_text, offer):
    response = requests.post(
        GROQ_URL,
        headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
        json={
            "model": MODEL,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": ADAPT_PROMPT},
                {"role": "user", "content": f"Offre :\n{offer}\n\nCV :\n{_hide_contacts(cv_text)}"},
            ],
        },
        timeout=300,
    )
    response.raise_for_status()
    text = json.loads(response.json()["choices"][0]["message"]["content"])["cv"]

    # Les coordonnées sont ajoutées ici, sans être envoyées à l'IA
    contacts = re.findall(r"[\w.+-]+@[\w-]+\.\w+|(?:\+212|0)[\d .-]{8,}\d", cv_text)
    if contacts:
        lines = text.split("\n")
        lines.insert(1, " | ".join(dict.fromkeys(contacts)))
        text = "\n".join(lines)
    return text


def to_docx(text):
    document = Document()
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("## "):
            document.add_heading(line[3:], level=1)
        elif line.startswith("# "):
            document.add_heading(line[2:], level=0)
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        elif line:
            document.add_paragraph(line)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def show_adapted_cv(cv_result, item, index, consent):
    key = f'cv_{cv_result.get("id")}_{item.get("job_id") or index}'

    if st.button("📝 Générer mon CV adapté à cette offre", key=f"btn_{key}",
                 use_container_width=True, disabled=not consent):
        offer = f'{item.get("job_title", "")}\n{(item.get("description") or "")[:3000]}'
        try:
            with st.spinner("Adaptation de votre CV..."):
                st.session_state[key] = adapt_cv(cv_result.get("extracted_text") or "", offer)
        except (requests.RequestException, ValueError, KeyError, TypeError):
            st.error("Adaptation impossible. Vérifiez la clé GROQ_API_KEY et réessayez.")

    if key in st.session_state:
        text = st.text_area("Relisez et corrigez avant de télécharger", key=key, height=450)
        st.download_button("Télécharger en Word", to_docx(text), file_name="CV_adapte.docx",
                           key=f"dl_{key}", use_container_width=True)