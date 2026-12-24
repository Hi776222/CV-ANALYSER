
import streamlit as st

from styles import apply_styles, sidebar_brand
from services.auth import require_auth, logout_button, current_user


st.set_page_config(
    page_title="Smart CV Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_styles()

api = require_auth()
user = current_user()

if not user:
    st.stop()

sidebar_brand()
logout_button()

first_name = user.get("first_name", "")
last_name = user.get("last_name", "")
username = user.get("username", "Utilisateur")

display_name = f"{first_name} {last_name}".strip() or username
email = user.get("email") or "Non renseigné"

is_admin = user.get("is_staff") or user.get("is_superuser")


# =====================================================
# HERO
# =====================================================

with st.container(border=True):
    st.title(f"Bienvenue, {display_name} 👋")

    st.subheader("Votre espace personnel Smart CV Analyzer.")

    st.write(
        "Analysez votre CV, découvrez vos compétences et trouvez "
        "les opportunités qui correspondent à votre profil."
    )


# =====================================================
# NAVIGATION
# =====================================================

st.header("Votre espace personnel")
st.write("Accédez aux fonctionnalités de votre espace.")

col1, col2 = st.columns(2)

with col1:
    st.page_link(
        "pages/1_Analyser_mon_CV.py",
        label="📄 Analyser mon CV",
        use_container_width=True,
    )

    st.page_link(
        "pages/2_Mes_competences.py",
        label="🧠 Mes compétences",
        use_container_width=True,
    )

    st.page_link(
        "pages/3_Offres_recommandees.py",
        label="🎯 Offres recommandées",
        use_container_width=True,
    )

with col2:
    st.page_link(
        "pages/4_Explorer_les_offres.py",
        label="🔎 Explorer les offres",
        use_container_width=True,
    )

    st.page_link(
        "pages/5_Suivi_candidatures.py",
        label="📋 Suivi des candidatures",
        use_container_width=True,
    )

    if is_admin:
        st.page_link(
            "pages/6_Administration.py",
            label="⚙️ Administration",
            use_container_width=True,
        )


# =====================================================
# PROFILE
# =====================================================

st.divider()
st.header("Votre profil")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        label="Nom d'utilisateur",
        value=username,
    )

with col2:
    st.metric(
        label="Email",
        value=email,
    )

with col3:
    st.metric(
        label="Type de compte",
        value="Administrateur" if is_admin else "Utilisateur",
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "SMART CV ANALYZER — Votre carrière commence ici."
)
