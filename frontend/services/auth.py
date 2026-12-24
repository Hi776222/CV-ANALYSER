
import streamlit as st

from services.api_client import APIClient, APIError


def require_auth():
    """Afficher Login/Inscription et protéger les pages."""

    api = APIClient()

    if api.is_authenticated():
        if not st.session_state.get("current_user"):
            try:
                st.session_state["current_user"] = api.me()
            except Exception:
                api.logout()
                st.rerun()

        return api

    st.title("SMART CV ANALYZER")
    st.subheader("Bienvenue")

    login_tab, register_tab = st.tabs(
        ["Se connecter", "Créer un compte"]
    )

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Nom d'utilisateur")
            password = st.text_input(
                "Mot de passe",
                type="password",
            )
            submitted = st.form_submit_button(
                "Se connecter",
                use_container_width=True,
            )

        if submitted:
            if not username or not password:
                st.warning("Veuillez remplir tous les champs.")
            else:
                try:
                    user = api.login(username, password)
                    st.session_state["current_user"] = user
                    st.success("Connexion réussie.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    with register_tab:
        with st.form("register_form"):
            first_name = st.text_input("Prénom")
            last_name = st.text_input("Nom")
            email = st.text_input("Email")
            new_username = st.text_input("Nom d'utilisateur")
            new_password = st.text_input(
                "Mot de passe",
                type="password",
            )
            password_confirm = st.text_input(
                "Confirmer le mot de passe",
                type="password",
            )

            registered = st.form_submit_button(
                "Créer mon compte",
                use_container_width=True,
            )

        if registered:
            if not all([
                first_name,
                last_name,
                email,
                new_username,
                new_password,
                password_confirm,
            ]):
                st.warning("Veuillez remplir tous les champs.")
            elif new_password != password_confirm:
                st.error("Les mots de passe ne correspondent pas.")
            else:
                try:
                    api.register(
                        username=new_username,
                        email=email,
                        password=new_password,
                        password_confirm=password_confirm,
                        first_name=first_name,
                        last_name=last_name,
                    )
                    st.success(
                        "Compte créé. Vous pouvez maintenant vous connecter."
                    )
                except Exception as exc:
                    st.error(str(exc))

    st.stop()


def logout_button():
    """Déconnecter l'utilisateur."""
    if st.sidebar.button("Se déconnecter", use_container_width=True):
        APIClient().logout()
        st.rerun()


def current_user():
    return st.session_state.get("current_user", {})
