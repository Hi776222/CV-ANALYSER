
import os
import sys

import requests
import streamlit as st

FRONTEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if FRONTEND_DIR not in sys.path:
    sys.path.insert(0, FRONTEND_DIR)

from styles import apply_styles, sidebar_brand
from services.api_client import APIClient


# =====================================================
# CONFIGURATION
# =====================================================

API_URL = os.getenv("DJANGO_API_URL", "http://127.0.0.1:8000")
api = APIClient(API_URL)

st.set_page_config(
    page_title="Analyser mon CV | Smart CV",
    page_icon="📄",
    layout="wide",
)

apply_styles()
sidebar_brand()


# =====================================================
# CSS - PAGE ANALYSER CV
# =====================================================

st.markdown("""
<style>

/* =========================================
   LIGHT THEME
   ========================================= */

.stApp {
    background: #F5F8FE !important;
    color: #172033 !important;
}

section.main p,
section.main label,
section.main span,
section.main li {
    color: #172033;
}

/* =========================================
   FILE UPLOADER - COMPLETE FIX
   ========================================= */

/* Main uploader area */
[data-testid="stFileUploader"] {
    background: #FFFFFF !important;
    color: #172033 !important;
    border-radius: 14px !important;
}

/* Dropzone */
[data-testid="stFileUploaderDropzone"] {
    background: #FFFFFF !important;
    border: 2px dashed #7898D6 !important;
    border-radius: 14px !important;
}

/* Dropzone text */
[data-testid="stFileUploaderDropzone"] * {
    color: #172033 !important;
    -webkit-text-fill-color: #172033 !important;
}

/* Selected file card */
[data-testid="stFileUploaderFile"],
[data-testid="stFileUploader"] [class*="uploadedFile"],
[data-testid="stFileUploader"] [class*="UploadedFile"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    color: #172033 !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 12px !important;
    box-shadow: none !important;
    opacity: 1 !important;
}

/* All selected file text */
[data-testid="stFileUploaderFile"] *,
[data-testid="stFileUploader"] [class*="uploadedFile"] *,
[data-testid="stFileUploader"] [class*="UploadedFile"] * {
    color: #172033 !important;
    -webkit-text-fill-color: #172033 !important;
    opacity: 1 !important;
}

/* Selected filename */
[data-testid="stFileUploaderFile"] p,
[data-testid="stFileUploaderFile"] span,
[data-testid="stFileUploaderFile"] small {
    color: #172033 !important;
    -webkit-text-fill-color: #172033 !important;
    font-weight: 600 !important;
}

/* File icon */
[data-testid="stFileUploaderFile"] svg {
    color: #2855B8 !important;
}

/* Remove file button */
[data-testid="stFileUploaderFile"] button {
    background: #FFFFFF !important;
    color: #172033 !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 50% !important;
}

[data-testid="stFileUploaderFile"] button svg {
    color: #2855B8 !important;
    fill: #2855B8 !important;
}

/* Browse button */
[data-testid="stFileUploader"] button {
    background: #2855B8 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: 1px solid #2855B8 !important;
    border-radius: 9px !important;
}

[data-testid="stFileUploader"] button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* =========================================
   TEXT INPUTS
   ========================================= */

.stTextInput input,
.stTextArea textarea {
    background: #FFFFFF !important;
    color: #172033 !important;
    -webkit-text-fill-color: #172033 !important;
    border: 1px solid #AAB8CE !important;
}

.stTextInput label,
.stTextArea label,
.stSelectbox label {
    color: #172033 !important;
    font-weight: 700 !important;
}

/* =========================================
   SELECTBOX
   ========================================= */

.stSelectbox [data-baseweb="select"] > div {
    background: #FFFFFF !important;
    color: #172033 !important;
    border-color: #AAB8CE !important;
}

.stSelectbox [data-baseweb="select"] * {
    color: #172033 !important;
    -webkit-text-fill-color: #172033 !important;
}

[data-baseweb="popover"],
[data-baseweb="menu"] {
    background: #FFFFFF !important;
}

[data-baseweb="menu"] * {
    color: #172033 !important;
}

/* =========================================
   BUTTONS
   ========================================= */

.stApp .stButton > button,
.stApp .stFormSubmitButton > button,
.stApp .stLinkButton > a {
    background: #2855B8 !important;
    color: #FFFFFF !important;
    border: 1px solid #2855B8 !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
}

.stApp .stButton > button *,
.stApp .stFormSubmitButton > button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

.stApp .stButton > button:hover {
    background: #193F94 !important;
}

/* =========================================
   SUCCESS MESSAGES
   ========================================= */

[data-testid="stAlert"] {
    background: #17633B !important;
    border: 1px solid #17633B !important;
    border-radius: 10px !important;
}

[data-testid="stAlert"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* =========================================
   METRICS
   ========================================= */

[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #CCD6E6 !important;
    border-radius: 13px !important;
    padding: 1rem !important;
}

[data-testid="stMetricLabel"],
[data-testid="stMetricValue"] {
    color: #14264B !important;
}

/* =========================================
   EXPANDER - OCR
   ========================================= */

[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid #CCD6E6 !important;
    border-radius: 12px !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary *,
[data-testid="stExpander"] p {
    color: #172033 !important;
}

/* OCR extracted text */
.stTextArea textarea,
.stTextArea textarea:disabled {
    background: #FFFFFF !important;
    color: #172033 !important;
    -webkit-text-fill-color: #172033 !important;
    opacity: 1 !important;
    font-size: 14px !important;
    line-height: 1.7 !important;
    border: 1px solid #AAB8CE !important;
}

/* =========================================
   FOOTER
   ========================================= */

.footer {
    color: #46536B !important;
    text-align: center;
    padding-top: 2rem;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# DISPLAY HELPERS
# =====================================================

def show_success(message):

    st.markdown(
        f"""
        <div style="
            background:#17633B;
            color:white;
            padding:15px 18px;
            border-radius:10px;
            font-weight:600;
            margin:10px 0 15px 0;
        ">
            <span style="color:white !important;">
                ✓ {message}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# =====================================================
# 1. AUTHENTICATION
# =====================================================

st.markdown(
    '<div class="section-heading">Votre espace personnel</div>',
    unsafe_allow_html=True,
)

if not st.session_state.get("access_token"):

    with st.container(border=True):

        st.subheader("Connexion")

        st.caption("Connectez-vous pour analyser votre CV.")

        with st.form("login_form"):

            username = st.text_input("Nom d'utilisateur")

            password = st.text_input(
                "Mot de passe",
                type="password",
            )

            login_clicked = st.form_submit_button(
                "Se connecter",
                use_container_width=True,
            )

        if login_clicked:

            if not username or not password:

                st.warning("Veuillez saisir vos identifiants.")

            else:

                try:

                    tokens = api.login(username, password)

                    st.session_state["access_token"] = tokens["access"]

                    st.session_state["refresh_token"] = tokens.get(
                        "refresh"
                    )

                    st.rerun()

                except requests.RequestException as exc:

                    message = (
                        "Identifiants incorrects ou serveur indisponible."
                    )

                    if exc.response is not None:

                        try:
                            message = exc.response.json().get(
                                "detail",
                                message,
                            )
                        except (ValueError, AttributeError):
                            pass

                    st.error(message)

    st.stop()


show_success("Vous êtes connecté.")

if st.button("Se déconnecter"):

    st.session_state.pop("access_token", None)
    st.session_state.pop("refresh_token", None)
    st.session_state.pop("cv_result", None)
    st.session_state.pop("recommendations", None)

    st.rerun()


# =====================================================
# 2. CV UPLOAD
# =====================================================

st.markdown(
    '<div class="section-heading">Importer votre CV</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="section-subtitle">'
    'Formats acceptés : PDF, DOCX, JPG, JPEG et PNG '
    '· Taille maximale : 10 MB'
    '</div>',
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "Glissez votre CV ici ou choisissez un fichier",
    type=["pdf", "docx", "jpg", "jpeg", "png"],
    key="cv_uploader",
)

if uploaded_file is not None:

    file_size_mb = uploaded_file.size / (1024 * 1024)

    st.write(f"**Document :** {uploaded_file.name}")

    st.write(f"**Taille :** {file_size_mb:.2f} MB")

    if uploaded_file.size > 10 * 1024 * 1024:

        st.error("Le fichier dépasse la limite de 10 MB.")

    elif st.button(
        "Analyser mon CV",
        type="primary",
        use_container_width=True,
    ):

        try:

            with st.spinner(
                "Extraction du texte et détection des compétences..."
            ):

                cv_result = api.upload_cv(uploaded_file)

            st.session_state["cv_result"] = cv_result

            st.session_state.pop("recommendations", None)

            st.rerun()

        except requests.RequestException as exc:

            message = "Impossible de communiquer avec le serveur."

            if exc.response is not None:

                try:
                    message = exc.response.json()
                except ValueError:
                    pass

            st.error(f"Erreur lors de l'analyse : {message}")


# =====================================================
# 3. CV ANALYSIS RESULTS
# =====================================================

cv_result = st.session_state.get("cv_result")

if cv_result:

    st.divider()

    st.markdown(
        '<div class="section-heading">Résultat de votre analyse</div>',
        unsafe_allow_html=True,
    )

    if cv_result.get("status") != "analyzed":

        st.error(
            cv_result.get("error_message")
            or "L'analyse du CV a échoué."
        )

    else:

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                "CV ID",
                cv_result.get("id", "-"),
            )

        with col2:

            st.metric(
                "Texte extrait",
                f'{cv_result.get("text_length", 0):,} caractères',
            )

        with col3:

            skills = cv_result.get("skills") or []

            st.metric(
                "Compétences détectées",
                len(skills),
            )

        # SKILLS
        st.subheader("Vos compétences")

        if skills:

            st.write(" · ".join(skills))

        else:

            st.warning("Aucune compétence détectée.")

        # OCR TEXT
        with st.expander("Consulter le texte extrait"):

            extracted_text = cv_result.get("extracted_text") or ""

            if extracted_text.strip():

                st.text_area(
                    "Contenu extrait de votre CV",
                    value=extracted_text,
                    height=500,
                    disabled=True,
                    key="extracted_cv_text",
                )

            else:

                st.warning("Aucun texte extrait de ce document.")

        # =================================================
        # 4. JOB RECOMMENDATIONS
        # =================================================

        st.divider()

        st.markdown(
            '<div class="section-heading">'
            'Vos opportunités professionnelles'
            '</div>',
            unsafe_allow_html=True,
        )

        country = st.selectbox(
            "Pays des offres",
            options=["Morocco", "All countries"],
            format_func=lambda value: (
                "Maroc" if value == "Morocco" else "Tous les pays"
            ),
        )

        top_n = st.selectbox(
            "Nombre de recommandations",
            options=[5, 10, 20],
            index=1,
        )

        if st.button(
            "Trouver les offres",
            type="primary",
            use_container_width=True,
        ):

            try:

                with st.spinner(
                    "Calcul des scores et recherche des meilleures offres..."
                ):

                    result = api.generate_recommendations(
                        cv_id=cv_result["id"],
                        country=(
                            "Morocco"
                            if country == "Morocco"
                            else None
                        ),
                        top_n=top_n,
                    )

                st.session_state["recommendations"] = result

                st.rerun()

            except requests.RequestException as exc:

                message = "Impossible de générer les recommandations."

                if exc.response is not None:

                    try:
                        message = exc.response.json()
                    except ValueError:
                        pass

                st.error(f"Erreur : {message}")


# =====================================================
# 5. DISPLAY RECOMMENDATIONS
# =====================================================

recommendations = st.session_state.get("recommendations")

if recommendations:

    st.divider()

    st.subheader("Les offres qui correspondent à votre profil")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Offres analysées",
            recommendations.get("total_jobs_analyzed", 0),
        )

    with col2:

        st.metric(
            "Recommandations",
            recommendations.get("total_recommendations", 0),
        )

    results = recommendations.get("results") or []

    if not results:

        st.warning(
            "Aucune recommandation trouvée pour ce profil."
        )

    else:

        for index, item in enumerate(results, start=1):

            score = float(item.get("score") or 0)

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:

                    st.markdown(
                        f"### {index}. "
                        f"{item.get('job_title') or 'Offre'}"
                    )

                    st.write(
                        f"**Entreprise :** "
                        f"{item.get('company') or 'Non renseignée'}"
                    )

                with col2:

                    st.metric(
                        "Match",
                        f"{score:.1f}%",
                    )

                st.progress(
                    max(0.0, min(score / 100, 1.0))
                )

                info_col1, info_col2 = st.columns(2)

                with info_col1:

                    st.write(
                        f"**Localisation :** "
                        f"{item.get('job_location') or 'Non renseignée'}"
                    )

                    st.write(
                        f"**Pays :** "
                        f"{item.get('job_country') or 'Non renseigné'}"
                    )

                with info_col2:

                    st.write(
                        f"**Type :** "
                        f"{item.get('offer_type') or 'Non renseigné'}"
                    )

                    st.write(
                        f"**Salaire :** "
                        f"{item.get('salary') or 'Non communiqué'}"
                    )

                matched = item.get("matched_skills") or []

                missing = item.get("missing_skills") or []

                st.write("**Compétences correspondantes :**")

                st.write(
                    ", ".join(matched)
                    if matched
                    else "Aucune détectée"
                )

                st.write("**Compétences à développer :**")

                st.write(
                    ", ".join(missing)
                    if missing
                    else "Aucune indiquée"
                )

                with st.expander("Détails de la recommandation"):

                    st.write(
                        item.get("explanation") or "Aucun détail."
                    )

                job_url = item.get("job_url")

                if (
                    isinstance(job_url, str)
                    and job_url.startswith(("http://", "https://"))
                ):

                    st.link_button(
                        "Consulter l'offre",
                        job_url,
                    )


# =====================================================
# 6. FOOTER
# =====================================================

st.markdown(
    '<div class="footer">'
    'SMART CV ANALYZER · YOUR CAREER, SMARTER'
    '</div>',
    unsafe_allow_html=True,
)
