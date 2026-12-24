
import streamlit as st

from styles import apply_styles, sidebar_brand
from services.auth import require_auth, logout_button
from services.api_client import APIClient


st.set_page_config(
    page_title="Offres recommandées | Smart CV Analyzer",
    page_icon="🎯",
    layout="wide",
)

apply_styles()

api = require_auth()

sidebar_brand()
logout_button()

st.title("🎯 Offres recommandées")
st.caption("Recommandations personnalisées calculées avec le pipeline Streaming.")

# =====================================================
# LOAD ANALYZED CVS
# =====================================================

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

# =====================================================
# FILTERS
# =====================================================

st.divider()
st.subheader("🔎 Filtrer les opportunités")

col1, col2 = st.columns(2)

with col1:
    country = st.selectbox(
        "Pays",
        ["Tous", "Maroc"],
        index=0,
    )

    city = st.text_input(
        "Ville",
        placeholder="Exemple : Casablanca, Rabat, Tanger...",
    )

    contract_type = st.selectbox(
        "Type de contrat",
        [
            "Tous",
            "CDI",
            "CDD",
            "Stage",
            "Freelance",
            "Intérim",
        ],
    )

with col2:
    search = st.text_input(
        "Mot-clé",
        placeholder="Exemple : Python, Data Engineer, SQL...",
    )

    top_n = st.select_slider(
        "Nombre de recommandations",
        options=[5, 10, 15, 20, 30, 50],
        value=10,
    )

st.caption(
    "Les filtres ville et contrat recherchent actuellement les termes "
    "dans le titre et la description des offres Streaming."
)

# =====================================================
# GENERATE STREAMING RECOMMENDATIONS
# =====================================================

if st.button(
    "🎯 Générer mes recommandations",
    type="primary",
    use_container_width=True,
):
    try:
        with st.spinner("Analyse des offres Streaming en cours..."):
            result = api.generate_streaming_recommendations(
                cv_id=cv_id,
                country=None if country == "Tous" else country,
                candidate_location=city.strip() or None,
                contract_type=None if contract_type == "Tous" else contract_type,
                search=search.strip() or None,
                top_n=top_n,
            )

        st.session_state["recommendations"] = result
        st.session_state["recommendations_cv_id"] = cv_id
        st.session_state["recommendations_filters"] = {
            "country": country,
            "city": city,
            "contract_type": contract_type,
            "search": search,
            "top_n": top_n,
        }

    except Exception as exc:
        st.error(f"Impossible de générer les recommandations : {exc}")

# =====================================================
# DISPLAY RESULTS
# =====================================================

result = st.session_state.get("recommendations")

if st.session_state.get("recommendations_cv_id") != cv_id:
    result = None

if result:
    offers = result

    if isinstance(result, dict):
        offers = (
            result.get("results")
            or result.get("recommendations")
            or result.get("matches")
            or []
        )

    if isinstance(offers, dict):
        offers = offers.get("results", [])

    if not isinstance(offers, list):
        offers = []

    st.divider()

    total = (
        result.get("total_jobs_analyzed", len(offers))
        if isinstance(result, dict)
        else len(offers)
    )

    st.subheader(f"🎯 {len(offers)} offre(s) recommandée(s)")
    st.caption(f"{total} offre(s) Streaming analysée(s).")

    if not offers:
        st.info(
            "Aucune offre ne correspond à ces critères. "
            "Essayez d'élargir vos filtres."
        )
    else:
        for index, offer in enumerate(offers, start=1):
            title = (
                offer.get("job_title")
                or offer.get("title")
                or "Offre sans titre"
            )

            company = offer.get("company") or "Non précisée"

            location = (
                offer.get("job_location")
                or offer.get("location")
                or "Non précisée"
            )

            score = offer.get(
                "match_score",
                offer.get("score", 0),
            )

            url = offer.get("job_url") or offer.get("url")

            try:
                score_value = float(score or 0)
            except (ValueError, TypeError):
                score_value = 0

            with st.container(border=True):
                col1, col2 = st.columns([4, 1])

                with col1:
                    st.markdown(f"### {index}. {title}")
                    st.write(f"**Entreprise :** {company}")
                    st.write(f"**Localisation :** {location}")

                    matched = offer.get("matched_skills") or []
                    missing = offer.get("missing_skills") or []

                    if matched:
                        st.write("**Compétences correspondantes :**")
                        st.write(", ".join(map(str, matched)))

                    if missing:
                        st.write("**Compétences à développer :**")
                        st.write(", ".join(map(str, missing)))

                    if offer.get("posted_at"):
                        st.caption(f"Date : {offer['posted_at']}")

                    if url:
                        st.link_button(
                            "Consulter l'offre",
                            url,
                        )

                with col2:
                    st.metric("Match", f"{score_value:.1f}%")

else:
    st.info(
        "Sélectionnez votre CV, choisissez vos filtres, "
        "puis cliquez sur Générer mes recommandations."
    )
