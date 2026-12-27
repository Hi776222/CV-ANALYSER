import html
import unicodedata

import requests
import streamlit as st

from styles import apply_styles, sidebar_brand
from services.auth import require_auth, logout_button
from services.cv_advisor import show_offer_advice
from services.cv_pro import show_adapted_cv
st.set_page_config(page_title="Analyser mon CV | Smart CV", page_icon="📄", layout="wide")
apply_styles()
api = require_auth()
sidebar_brand()
logout_button()

st.markdown("""<style>
.top { background:linear-gradient(125deg,#101B3D 0%,#2449D8 100%); border-radius:22px; padding:2rem 2.2rem; margin-bottom:1.4rem; }
.stApp .top h1 { color:#FFF; margin:0; padding:0; font-size:2rem; }
.stApp .top p { color:#D5DEFF; margin:.5rem 0 0; }
.stats, .skills { display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:14px; margin-bottom:14px; }
.box { background:#FFF; border:1px solid #E1E6F2; border-radius:16px; padding:1.1rem 1.25rem; }
.box small { color:#5B678A; display:block; }
.box strong { font-size:1.7rem; color:#2449D8; }
.box h4 { margin:0 0 .7rem; padding:0; font-size:1rem; }
.chip { display:inline-block; padding:5px 12px; margin:0 6px 7px 0; border-radius:20px; font-size:.82rem; font-weight:600; background:#EDF1FF; color:#1A36A8; }
.chip.green { background:#DDF7EE; color:#08735A; }
.chip.orange { background:#FFF0DC; color:#8A4B00; }
.job { background:#FFF; border:1px solid #E1E6F2; border-radius:18px; padding:1.3rem 1.4rem; margin-bottom:14px; }
.job:hover { border-color:#2449D8; }
.job-top { display:flex; justify-content:space-between; gap:1rem; }
.job h3 { margin:0 0 .25rem; padding:0; font-size:1.12rem; line-height:1.4; }
.meta { color:#5B678A; margin:0 0 .8rem; font-size:.92rem; }
.ring { flex:0 0 68px; height:68px; border-radius:50%; display:grid; place-items:center; background:conic-gradient(#2449D8 var(--p),#E6EBF8 0); }
.ring span { width:54px; height:54px; border-radius:50%; background:#FFF; display:grid; place-items:center; font-weight:800; font-size:.88rem; }
.job details { margin:.4rem 0 .8rem; color:#43507A; font-size:.88rem; }
.stApp .job a.apply { display:inline-block; background:#2449D8; color:#FFF; padding:8px 18px; border-radius:10px; font-weight:700; text-decoration:none; }
</style>
<div class="top"><h1>Analyser mon CV</h1>
<p>Importez votre CV, vérifiez vos compétences et trouvez les offres adaptées.</p></div>""", unsafe_allow_html=True)


def esc(value):
    return html.escape(str(value))


def chips(items, color=""):
    return "".join(f'<span class="chip {color}">{esc(i)}</span>' for i in items)


def error_message(exc, default):
    if exc.response is not None:
        try:
            return exc.response.json()
        except ValueError:
            pass
    return default


def classify(skills):
    soft = ("equipe", "team", "probleme", "problem", "organisation", "temps", "time",
            "communication", "rigueur", "rigou", "autonom", "adapt", "serieu", "motiv",
            "ponctu", "dynami", "leadership", "relationnel")
    groups = {"Techniques": [], "Transversales": [], "Langues": []}
    for skill in skills:
        key = unicodedata.normalize("NFKD", skill.lower()).encode("ascii", "ignore").decode()
        if key in ("francais", "arabe", "anglais"):
            groups["Langues"].append(skill)
        elif any(word in key for word in soft):
            groups["Transversales"].append(skill)
        else:
            groups["Techniques"].append(skill)
    return groups


def job_card(item):
    score = max(0.0, min(float(item.get("score") or 0), 100.0))
    meta = [item.get("company"), item.get("job_location"), item.get("offer_type"), item.get("salary")]
    body = ""
    if item.get("matched_skills"):
        body += "<div>" + chips(item["matched_skills"], "green") + "</div>"
    if item.get("missing_skills"):
        body += "<div><small>À développer</small><br>" + chips(item["missing_skills"], "orange") + "</div>"
    if item.get("explanation"):
        body += f'<details><summary>Pourquoi cette offre ?</summary>{esc(item["explanation"])}</details>'
    url = item.get("job_url")
    if isinstance(url, str) and url.startswith(("http://", "https://")):
        body += f'<a class="apply" href="{esc(url)}" target="_blank" rel="noopener">Consulter l’offre</a>'
    st.markdown(
        f'<div class="job"><div class="job-top"><div><h3>{esc(item.get("job_title") or "Offre")}</h3>'
        f'<p class="meta">{", ".join(esc(m) for m in meta if m)}</p></div>'
        f'<div class="ring" style="--p:{score}%"><span>{score:.0f}%</span></div></div>{body}</div>',
        unsafe_allow_html=True,
    )


uploaded_file = st.file_uploader(
    "Votre CV (PDF, DOCX, JPG ou PNG, 10 MB maximum)",
    type=["pdf", "docx", "jpg", "jpeg", "png"],
    key="cv_uploader",
)

if uploaded_file is not None:
    if uploaded_file.size > 10 * 1024 * 1024:
        st.error("Le fichier dépasse la limite de 10 MB.")
    elif st.button("Analyser mon CV", type="primary", use_container_width=True):
        try:
            with st.spinner("Extraction du texte et détection des compétences..."):
                st.session_state["cv_result"] = api.upload_cv(uploaded_file)
            st.session_state.pop("recommendations", None)
            st.rerun()
        except requests.RequestException as exc:
            st.error(f"Erreur lors de l'analyse : {error_message(exc, 'serveur injoignable')}")

cv_result = st.session_state.get("cv_result")

if cv_result and cv_result.get("status") != "analyzed":
    st.error(cv_result.get("error_message") or "L'analyse du CV a échoué.")

elif cv_result:
    skills = (cv_result.get("original_skills")
              or (cv_result.get("extracted_data") or {}).get("original_skills") or [])
    groups = classify(skills)

    st.header("Vos compétences")
    stats = [("Compétences détectées", len(skills)), ("Techniques", len(groups["Techniques"])),
             ("Transversales", len(groups["Transversales"]))]
    st.markdown('<div class="stats">' + "".join(
        f'<div class="box"><small>{label}</small><strong>{value}</strong></div>' for label, value in stats
    ) + "</div>", unsafe_allow_html=True)

    if skills:
        st.markdown('<div class="skills">' + "".join(
            f'<div class="box"><h4>{title}</h4>{chips(items)}</div>' for title, items in groups.items() if items
        ) + "</div>", unsafe_allow_html=True)
    else:
        st.warning("Aucune compétence détectée dans ce CV.")

    with st.expander("Consulter le texte extrait"):
        st.text_area("Contenu extrait", cv_result.get("extracted_text") or "", height=400, disabled=True)

    st.header("Trouver des offres")
    col1, col2 = st.columns(2)
    country = col1.selectbox("Pays des offres", ["Maroc", "Tous les pays"])
    top_n = col2.selectbox("Nombre de recommandations", [5, 10, 20], index=1)

    if st.button("Trouver les offres", type="primary", use_container_width=True):
        try:
            with st.spinner("Calcul des correspondances, cela peut prendre quelques minutes..."):
                st.session_state["recommendations"] = api.generate_streaming_recommendations(
                    cv_id=cv_result["id"],
                    country="Morocco" if country == "Maroc" else None,
                    top_n=top_n,
                )
        except requests.RequestException as exc:
            st.error(f"Erreur : {error_message(exc, 'Impossible de générer les recommandations.')}")

recommendations = st.session_state.get("recommendations")

if recommendations:
    results = recommendations.get("results") or []
    st.header(f"{len(results)} offre(s) pour votre profil")
    st.caption(f'{recommendations.get("total_jobs_analyzed", 0)} offres analysées')

    if not results:
        st.info("Aucune offre trouvée. Essayez « Tous les pays ».")
    consent = bool(results) and st.checkbox(
        "J’accepte que le texte de mon CV soit envoyé à Groq (IA externe) pour obtenir des conseils.")
    for index, item in enumerate(results):
        job_card(item)
        if cv_result and cv_result.get("status") == "analyzed":
            show_offer_advice(cv_result, item, index, consent)
            show_adapted_cv(cv_result, item, index, consent)