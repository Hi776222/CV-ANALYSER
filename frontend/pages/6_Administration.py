
import streamlit as st

from styles import apply_styles, sidebar_brand
from services.api_client import APIClient
from services.auth import require_auth, logout_button, current_user


st.set_page_config(
    page_title="Administration | Smart CV Analyzer",
    page_icon="⚙️",
    layout="wide",
)

apply_styles()

api = require_auth()
user = current_user()

sidebar_brand()
logout_button()

st.title("⚙️ Administration")
st.caption("Espace réservé aux administrateurs de Smart CV Analyzer.")

if not user.get("is_staff") and not user.get("is_superuser"):
    st.error("Accès refusé : vous n'avez pas les permissions administrateur.")
    st.stop()

st.success("Accès administrateur autorisé.")

col1, col2 = st.columns(2)

with col1:
    st.metric("Administrateur", user.get("username", "-"))

with col2:
    st.metric(
        "Type de compte",
        "Superuser" if user.get("is_superuser") else "Staff",
    )

st.divider()

st.subheader("Administration Django")

st.write(
    "La gestion complète des utilisateurs, CV et offres est disponible "
    "dans l'interface d'administration Django."
)

st.link_button(
    "Ouvrir Django Admin",
    f"{api.base_url}/admin/",
    use_container_width=True,
)

st.info(
    "Connectez-vous à Django Admin avec un compte administrateur Django. "
    "Les permissions sont vérifiées côté Backend."
)
