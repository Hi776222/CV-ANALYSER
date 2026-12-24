
import streamlit as st

from styles import apply_styles, sidebar_brand
from services.api_client import APIClient
from services.auth import require_auth, logout_button, current_user


st.set_page_config(
    page_title="Suivi des candidatures | Smart CV Analyzer",
    page_icon="📋",
    layout="wide",
)

apply_styles()

api = require_auth()
user = current_user()

sidebar_brand()
logout_button()

st.title("📋 Suivi de mes candidatures")
st.caption("Consultez et suivez l'état de vos candidatures.")

try:
    response = api.get_applications()
    applications = (
        response.get("results", response)
        if isinstance(response, dict)
        else response
    )
    applications = applications if isinstance(applications, list) else []

except Exception as exc:
    st.error(f"Impossible de charger vos candidatures : {exc}")
    st.stop()

statuses = {
    "draft": "Brouillon",
    "applied": "Envoyée",
    "interview": "Entretien",
    "accepted": "Acceptée",
    "rejected": "Refusée",
    "withdrawn": "Retirée",
}

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total", len(applications))

with col2:
    st.metric(
        "Envoyées",
        sum(1 for a in applications if a.get("status") == "applied"),
    )

with col3:
    st.metric(
        "Entretiens",
        sum(1 for a in applications if a.get("status") == "interview"),
    )

st.divider()

if not applications:
    st.info("Vous n'avez pas encore de candidature enregistrée.")
    st.page_link(
        "pages/4_Explorer_les_offres.py",
        label="Explorer les offres",
        icon="🔎",
    )
    st.stop()

for application in applications:
    job_title = application.get("job_title") or "Offre sans titre"
    company = application.get("company") or "Entreprise non précisée"
    status = application.get("status", "draft")
    status_label = statuses.get(status, status)
    application_id = application.get("id")

    with st.container(border=True):
        col1, col2 = st.columns([3, 1])

        with col1:
            st.subheader(job_title)
            st.write(f"**Entreprise :** {company}")
            st.write(f"**Statut :** {status_label}")
            st.write(
                f"**Date :** {application.get('created_at', 'Non précisée')}"
            )

            cv_filename = application.get("cv_filename")
            if cv_filename:
                st.write(f"**CV utilisé :** {cv_filename}")

        with col2:
            st.caption(f"Candidature #{application_id}")

        notes = application.get("notes") or ""

        if notes:
            st.write("**Notes :**")
            st.write(notes)

        with st.expander("Modifier mes notes"):
            new_notes = st.text_area(
                "Notes personnelles",
                value=notes,
                key=f"notes_{application_id}",
            )

            if st.button(
                "Enregistrer les notes",
                key=f"save_{application_id}",
            ):
                try:
                    api.update_application(
                        application_id,
                        new_notes,
                    )
                    st.success("Notes enregistrées.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
