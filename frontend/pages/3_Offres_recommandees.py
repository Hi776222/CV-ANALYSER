
import streamlit as st

from styles import apply_styles, sidebar_brand
from services.api_client import APIClient
from services.auth import require_auth, logout_button, current_user


st.set_page_config(
    page_title="Offres recommandées | Smart CV Analyzer",
    page_icon="🎯",
    layout="wide",
)

apply_styles()

api = require_auth()
user = current_user()

sidebar_brand()
logout_button()

st.title("🎯 Offres recommandées")
st.caption(
    "Des opportunités adaptées à votre profil grâce au traitement Streaming."
)

try:
    response = api.get_cvs()
    cvs = response.get("results", response) if isinstance(response, dict) else response
    cvs = cvs if isinstance(cvs, list) else []
except Exception as exc:
    st.error(f"Impossible de charger vos CV : {exc}")
    st.stop()

analyzed_cvs = [
    cv for cv in cvs
    if cv.get("status") == "analyzed"
]

if not analyzed_cvs:
    st.info("Analysez d'abord un CV pour recevoir des recommandations.")
    st.page_link(
        "pages/1_Analyser_mon_CV.py",
        label="Analyser mon CV",
        icon="📄",
    )
    st.stop()

cv_options = {
    f"{cv.get('original_filename', 'CV')} — #{cv.get('id')}": cv
    for cv in analyzed_cvs
}

selected_label = st.selectbox(
    "Sélectionner votre CV",
    list(cv_options.keys()),
)

selected_cv = cv_options[selected_label]
cv_id = selected_cv.get("id")

if st.button(
    "Générer mes recommandations",
    type="primary",
    use_container_width=True,
):
    try:
        with st.spinner("Analyse Streaming en cours..."):
            result = api.generate_streaming_recommendations(cv_id)

        st.session_state["recommendations"] = result
        st.session_state["recommendations_cv_id"] = cv_id

    except Exception as exc:
        st.error(f"Impossible de générer les recommandations : {exc}")

result = st.session_state.get("recommendations")

if st.session_state.get("recommendations_cv_id") != cv_id:
    result = None

if result:
    offers = result

    if isinstance(result, dict):
        offers = (
            result.get("recommendations")
            or result.get("results")
            or result.get("matches")
            or []
        )

    if isinstance(offers, dict):
        offers = offers.get("results", [])

    if not isinstance(offers, list):
        offers = []

    st.divider()
    st.subheader(f"{len(offers)} opportunité(s) trouvée(s)")

    if not offers:
        st.info("Aucune offre correspondante pour le moment.")
    else:
        for index, offer in enumerate(offers, start=1):
            title = offer.get("title") or offer.get("job_title") or "Offre sans titre"
            company = offer.get("company") or "Entreprise non précisée"
            location = offer.get("location") or offer.get("country") or "Non précisé"
            score = offer.get("match_score", offer.get("score", 0))
            url = offer.get("url") or offer.get("job_url")

            with st.container(border=True):
                col1, col2 = st.columns([4, 1])

                with col1:
                    st.markdown(f"### {index}. {title}")
                    st.write(f"**Entreprise :** {company}")
                    st.write(f"**Localisation :** {location}")

                    matched = offer.get("matched_skills", [])
                    missing = offer.get("missing_skills", [])

                    if matched:
                        st.write("**Compétences correspondantes :**")
                        st.write(", ".join(map(str, matched)))

                    if missing:
                        st.write("**Compétences à développer :**")
                        st.write(", ".join(map(str, missing)))

                    if url:
                        st.link_button(
                            "Consulter l'offre",
                            url,
                        )

                with col2:
                    try:
                        score_value = float(score or 0)
                    except (ValueError, TypeError):
                        score_value = 0

                    st.metric("Match", f"{score_value:.1f}%")

else:
    st.info(
        "Choisissez un CV puis cliquez sur « Générer mes recommandations »."
    )
