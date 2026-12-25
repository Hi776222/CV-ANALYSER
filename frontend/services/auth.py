import streamlit as st

from services.api_client import APIClient, APIError


HERO = """
<div class="hero">
<h1>Votre CV mérite la bonne offre</h1>
<p>Importez votre CV, découvrez vos compétences et trouvez les offres qui vous correspondent.</p>
<div class="scan">
<i style="width:55%"></i><i style="width:90%"></i><i style="width:75%"></i>
<span>Python</span><span>SQL</span><span>Machine Learning</span>
</div>
</div>
"""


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

    hero_col, form_col = st.columns([1, 1.1], gap="large")

    with hero_col:
        st.markdown(HERO, unsafe_allow_html=True)

    with form_col:
        _auth_forms(api)

    st.stop()


def _auth_forms(api):
    st.title("Bienvenue")
    st.write("Connectez-vous, ou créez votre compte en une minute.")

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
            col1, col2 = st.columns(2)
            first_name = col1.text_input("Prénom")
            last_name = col2.text_input("Nom")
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


def logout_button():
    """Déconnecter l'utilisateur."""
    if st.sidebar.button("Se déconnecter", use_container_width=True):
        APIClient().logout()
        st.rerun()


def current_user():
    return st.session_state.get("current_user", {})