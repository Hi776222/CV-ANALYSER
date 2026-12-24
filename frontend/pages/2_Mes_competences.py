
import streamlit as st

from styles import apply_styles, sidebar_brand
from services.api_client import APIClient
from services.auth import require_auth, logout_button, current_user


st.set_page_config(
    page_title="Mes compétences | Smart CV Analyzer",
    page_icon="🧠",
    layout="wide",
)

apply_styles()

api = require_auth()
user = current_user()

sidebar_brand()
logout_button()

st.sidebar.success(
    f"Connecté : {user.get('first_name') or user.get('username', '')}"
)

st.title("🧠 Mes compétences")
st.caption("Consultez les compétences extraites de vos CV.")

try:
    response = api.get_cvs()
    cvs = response.get("results", response) if isinstance(response, dict) else response

    if not isinstance(cvs, list):
        cvs = []

except Exception as exc:
    st.error(f"Impossible de charger vos CV : {exc}")
    st.stop()

if not cvs:
    st.info("Vous n'avez pas encore analysé de CV.")
    st.page_link(
        "pages/1_Analyser_mon_CV.py",
        label="Analyser mon CV",
        icon="📄",
    )
    st.stop()

analyzed_cvs = [
    cv for cv in cvs
    if cv.get("status") == "analyzed"
]

if not analyzed_cvs:
    st.warning("Aucun CV analysé pour le moment.")
    st.stop()

cv_options = {
    f"{cv.get('original_filename', 'CV')} — #{cv.get('id')}": cv
    for cv in analyzed_cvs
}

selected_label = st.selectbox(
    "Choisir un CV",
    list(cv_options.keys()),
)

selected_cv = cv_options[selected_label]

skills = selected_cv.get("skills") or []

if isinstance(skills, dict):
    skills = skills.get("skills", [])

if not isinstance(skills, list):
    skills = []

skills = [
    skill.get("name", "")
    if isinstance(skill, dict)
    else str(skill)
    for skill in skills
]

skills = sorted({
    skill.strip()
    for skill in skills
    if skill and skill.strip()
})

st.divider()

col1, col2 = st.columns(2)

with col1:
    st.metric("Compétences détectées", len(skills))

with col2:
    st.metric("CV sélectionné", f"#{selected_cv.get('id')}")

st.subheader("Liste de mes compétences")

if skills:
    columns = st.columns(3)

    for index, skill in enumerate(skills):
        with columns[index % 3]:
            st.markdown(
                f"""
                <div style="
                    background: rgba(70, 110, 190, 0.13);
                    border: 1px solid rgba(100, 140, 220, 0.35);
                    border-radius: 10px;
                    padding: 12px;
                    margin-bottom: 10px;
                    text-align: center;
                    font-weight: 600;
                ">
                    {skill}
                </div>
                """,
                unsafe_allow_html=True,
            )
else:
    st.info("Aucune compétence n'a été détectée dans ce CV.")

st.caption(
    "Ces compétences proviennent de l'analyse de votre propre CV."
)
