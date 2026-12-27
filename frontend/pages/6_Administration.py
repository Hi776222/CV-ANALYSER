import io
import json
from datetime import datetime
import html
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

import fitz  # PyMuPDF
import pytesseract
import requests
import streamlit as st
from deltalake import DeltaTable
from PIL import Image

from styles import apply_styles, sidebar_brand
from services.auth import require_auth, logout_button, current_user

# Décommentez si Tesseract n'est pas dans le PATH
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

st.set_page_config(page_title="Administration | Smart CV Analyzer", page_icon="⚙️", layout="wide")
apply_styles()
api = require_auth()
user = current_user()
sidebar_brand()
logout_button()

SKILLS = [
    "python", "java", "c#", "c++", "javascript", "typescript", "php", "sql", "django",
    "flask", "fastapi", "asp.net", ".net", "spring", "react", "angular", "vue", "mysql",
    "postgresql", "mongodb", "oracle", "spark", "kafka", "hadoop", "airflow", "nifi", "etl",
    "databricks", "microsoft fabric", "power bi", "tableau", "azure", "aws", "docker",
    "kubernetes", "git", "linux", "machine learning", "deep learning", "nlp", "rag",
    "tensorflow", "pytorch", "pandas", "scrum", "agile", "excel", "sap",
]


SKILLS += [
    "matlab", "simulink", "ltspice", "numpy", "scipy", "maple", "cao",
    "électrotechnique", "électronique de puissance", "génie électrique", "gestion de projet",
]
SKILLS += ["word", "powerpoint", "secrétariat", "archivage", "comptabilité", "autocad",
           "électricité", "maintenance", "automatisme", "énergie"]
SKILLS = list(dict.fromkeys(SKILLS))


def pick(data, *keys, default=""):
    for key in keys:
        if data.get(key) not in (None, ""):
            return data[key]
    return default


def title(job):
    return pick(job, "title", "job_title", "titre", "poste", default="Offre sans titre")


def company(job):
    return pick(job, "company", "company_name", "entreprise", "societe", default="Entreprise non précisée")


def offer_text(job):
    return f"{title(job)} {job.get('description', '')}"


def clean_name(value):
    name = re.sub(r"\.(pdf|png|jpe?g|docx?)$", "", str(value), flags=re.I)
    name = re.sub(r"^cv[ _-]+", "", name, flags=re.I)
    name = re.sub(r"(?<=[a-zé])(?=[A-Z])", " ", name)
    return name.replace("_", " ").strip() or str(value)


def candidate(cv):
    name = pick(cv, "candidate_name", "user_name", "username")
    for key in ("user", "owner", "candidate"):
        owner = cv.get(key)
        if not name and isinstance(owner, dict):
            name = pick(owner, "username", "email")
    # À défaut, le titre du CV
    return clean_name(name or pick(cv, "title", "original_filename", default=f"CV #{cv.get('id')}"))


def cv_label(cv):
    return f"{candidate(cv)} (#{cv.get('id')})"


def file_url(cv):
    url = pick(cv, "file_url", "file", "cv_file")
    return urljoin(api.base_url.rstrip("/") + "/", url) if url else ""


def find_skills(text, vocabulary=SKILLS):
    text = " ".join(str(text).lower().split())
    return [s for s in vocabulary
            if re.search(rf"(?<![\w+#]){re.escape(s)}(?![\w+#])", text)]


def ocr(image):
    return pytesseract.image_to_string(image, lang="fra+eng")


@st.cache_data(show_spinner=False)
def extract_text(content: bytes, filename: str):
    if not filename.lower().endswith(".pdf"):
        return ocr(Image.open(io.BytesIO(content)))
    pages = []
    with fitz.open(stream=content, filetype="pdf") as doc:
        for page in doc:
            text = page.get_text()
            if len(text.strip()) < 50:  # page scannée
                png = page.get_pixmap(dpi=250).tobytes("png")
                text = ocr(Image.open(io.BytesIO(png)))
            pages.append(text)
    return "\n".join(pages)


def cv_text(cv):
    if cv.get("extracted_text"):
        return cv["extracted_text"]
    url = file_url(cv)
    if not url:
        raise ValueError("Aucun fichier pour ce CV.")
    response = requests.get(url, timeout=30)
    if response.status_code == 404:
        raise ValueError("Fichier introuvable (404) : vérifiez media dans urls.py ou importez le CV.")
    response.raise_for_status()
    return extract_text(response.content, url.split("?")[0])


def load(method):
    try:
        data = getattr(api, method)()
        if isinstance(data, dict):
            data = data.get("results") or data.get("data") or []
        return data
    except Exception as exc:
        st.warning(f"Données indisponibles ({method}) : {exc}")
        return []


def add_full_description(job):
    """La table ne garde qu'un extrait : on lit la description complète sur la page de l'offre."""
    url = str(job.get("url") or "")
    if not url.startswith("https://jawb.ma/"):
        return job
    try:
        response = requests.get(url, timeout=15, headers={"User-Agent": "SmartCVAnalyzer (projet PFE)"})
        response.raise_for_status()
        page = response.content.decode("utf-8", errors="replace")
        page = re.sub(r"(?is)<(script|style).*?</\1>", " ", page)
        body = re.split(r"(?i)<h1", page, maxsplit=1)[1]
        body = re.split(r"(?i)À propos de l", body, maxsplit=1)[0]
        body = re.sub(r"(?i)</(p|li|h\d|div)>", "\n", "<h1" + body)
        text = html.unescape(re.sub(r"<[^>]+>", " ", body)).strip()
        if len(text) > len(str(job.get("description", ""))):
            job["description"] = text
    except Exception:
        pass  # on garde l'extrait
    return job


@st.cache_data(ttl=3600, show_spinner="Lecture des offres jawb...")
def load_jawb_jobs():
    """Offres jawb lues depuis la table Delta silver du projet."""
    relative = Path("data/lake/silver/job_postings_streaming")
    table = next((p / relative for p in Path(__file__).resolve().parents
                  if (p / relative).exists()), None)
    if table is None:
        raise FileNotFoundError(f"Table introuvable : {relative}")
    df = DeltaTable(str(table)).to_pandas()
    is_jawb = df.astype(str).apply(lambda c: c.str.contains("jawb", case=False)).any(axis=1)
    df = df[is_jawb].astype(object)
    df = df.where(df.notna(), "")
    df = df.loc[~df.astype(str).duplicated()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        offers = list(pool.map(add_full_description, df.to_dict("records")))
    unique = {}
    for offer in offers:
        key = re.sub(r"\W+", " ", f"{offer.get('title')} {offer.get('company')}".lower()).strip()
        unique[key] = offer
    return list(unique.values())


DECISIONS = Path(__file__).with_name("decisions_ats.json")


def read_decisions():
    try:
        return json.loads(DECISIONS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def validate(name, row):
    rows = [d for d in read_decisions()
            if (d["Candidat"], d["Poste"], d["Entreprise"]) != (name, row["Poste"], row["Entreprise"])]
    rows.append({"Date": f"{datetime.now():%d/%m/%Y %H:%M}", "Candidat": name,
                 **{k: row[k] for k in ("Poste", "Entreprise", "Score (%)", "Décision")}})
    DECISIONS.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


def evaluate(text, offer, asked, threshold):
    present = find_skills(text, asked)
    score = round(100 * len(present) / len(asked))
    return {
        "Décision": "✅ Accepté" if score >= threshold else "❌ Rejeté",
        "Score (%)": score,
        "Compétences": f"{len(present)}/{len(asked)}",
        "Poste": title(offer),
        "Entreprise": company(offer),
        "Présentes": ", ".join(present),
        "Manquantes": ", ".join(x for x in asked if x not in present),
    }


st.title("⚙️ Administration")
st.caption("Gestion des candidats, des CV et des offres de Smart CV Analyzer.")

if not user.get("is_staff") and not user.get("is_superuser"):
    st.error("Accès refusé : vous n'avez pas les permissions administrateur.")
    st.stop()

cvs = load("get_cvs")
try:
    jobs = load_jawb_jobs()
except Exception as exc:
    st.error(f"Lecture des offres jawb impossible : {exc}")
    jobs = []
applications = load("get_applications")
matchings = load("get_matching_results")

st.markdown("<style>[data-testid='stSidebarNav']{display:none}</style>", unsafe_allow_html=True)
st.sidebar.link_button("Django Admin", f"{api.base_url.rstrip('/')}/admin/", use_container_width=True)

tab_dash, tab_cv, tab_ats, tab_jobs, tab_history = st.tabs(
    ["📊 Dashboard", "👥 Candidats & CV", "🎯 ATS Matching", "💼 Offres", "📁 Historique"]
)

with tab_dash:
    a, b, c, d = st.columns(4)
    a.metric("CV disponibles", len(cvs))
    b.metric("Candidats identifiés", len({candidate(cv) for cv in cvs}))
    c.metric("Offres enregistrées", len(jobs))
    d.metric("Candidatures", len(applications))
    st.subheader("Dernières offres")
    for job in jobs[:5]:
        with st.container(border=True):
            st.write(f"**{title(job)}** — {company(job)}")

with tab_cv:
    if not cvs:
        st.info("Aucun CV retourné par l'API.")
    else:
        cv = st.selectbox("CV", cvs, format_func=cv_label, key="view_cv")
        st.write("**Compétences :**", ", ".join(map(str, cv.get("skills") or [])) or "-")
        if st.button("Lire le texte du CV"):
            try:
                st.text_area("Texte extrait", cv_text(cv), height=300)
            except Exception as exc:
                st.error(f"Lecture impossible : {exc}")

with tab_ats:
    upload = st.file_uploader("Importer un CV (sinon, choisir ci-dessous)",
                              type=["pdf", "png", "jpg", "jpeg"])
    cv = st.selectbox("CV enregistré", cvs, format_func=cv_label, key="ats_cv",
                      disabled=upload is not None)
    threshold = st.slider("Score minimum pour accepter (%)", 0, 100, 60)

    ready = bool(jobs and (upload or cv))
    name = clean_name(upload.name) if upload else (candidate(cv) if cv else "")
    source = (upload.name, upload.size) if upload else (cv or {}).get("id")

    def read_cv():
        return extract_text(upload.getvalue(), upload.name) if upload else cv_text(cv)

    tab_all, tab_one = st.tabs(["Toutes les offres", "Un poste"])

    with tab_all:
        if st.button("Trouver les offres qui acceptent ce CV", type="primary", disabled=not ready):
            try:
                with st.spinner("Comparaison avec toutes les offres..."):
                    text = read_cv()
                    rows = []
                    for offer in jobs:
                        asked = find_skills(offer_text(offer))
                        if len(asked) >= 3:  # trop peu pour juger sinon
                            row = evaluate(text, offer, asked, threshold)
                            if row["Présentes"]:
                                rows.append(row)
                rows.sort(key=lambda r: (r["Score (%)"], len(r["Présentes"])), reverse=True)
                st.session_state["ats_all"] = (source, threshold, rows)
            except Exception as exc:
                st.error(f"Analyse impossible : {exc}")

        saved = st.session_state.get("ats_all")
        if saved and saved[:2] == (source, threshold):
            rows = saved[2][:10]
            if not rows:
                st.warning("Aucune offre avec au moins 3 compétences n'a de point commun avec ce CV.")
            else:
                accepted = sum(r["Score (%)"] >= threshold for r in saved[2])
                st.info(f"{name} : accepté pour {accepted} offre(s).")
                st.dataframe(rows, use_container_width=True, hide_index=True)
                i = st.selectbox("Décision à valider", range(len(rows)),
                                 format_func=lambda n: f"{rows[n]['Décision']} | {rows[n]['Poste']}")
                if st.button("Valider la décision", key="valid_all"):
                    validate(name, rows[i])
                    st.success("Décision enregistrée.")

    with tab_one:
        if not jobs:
            st.info("Aucune offre disponible.")
        else:
            job = st.selectbox("Poste", jobs, format_func=lambda j: f"{title(j)} | {company(j)}")
            required = st.multiselect("Compétences exigées", SKILLS,
                                      default=find_skills(offer_text(job)),
                                      key=f"req_{title(job)}_{company(job)}")
            current = (source, threshold, title(job), company(job), tuple(required))
            if st.button("Analyser", type="primary", disabled=not ready):
                if not required:
                    st.warning("Choisissez au moins une compétence exigée.")
                else:
                    try:
                        with st.spinner("Extraction et comparaison..."):
                            row = evaluate(read_cv(), job, required, threshold)
                        st.session_state["ats_one"] = (current, row)
                    except Exception as exc:
                        st.error(f"Analyse impossible : {exc}")

            saved = st.session_state.get("ats_one")
            if saved and saved[0] == current:
                row = saved[1]
                st.metric("Score ATS", f"{row['Score (%)']} %", row["Compétences"], delta_color="off")
                (st.success if row["Score (%)"] >= threshold else st.error)(row["Décision"])
                st.write("**Présentes :** " + (row["Présentes"] or "aucune"))
                st.write("**Manquantes :** " + (row["Manquantes"] or "aucune"))
                if st.button("Valider la décision", key="valid_one"):
                    validate(name, row)
                    st.success("Décision enregistrée.")

with tab_jobs:
    query = st.text_input("Rechercher une offre").lower()
    shown = [j for j in jobs if query in f"{title(j)} {company(j)} {j.get('location', '')}".lower()]
    st.metric("Offres affichées", len(shown))
    for job in shown:
        with st.expander(f"{title(job)} | {company(job)}"):
            st.write(f"**Localisation :** {job.get('location') or 'Non précisée'}")
            st.write(pick(job, "description", "job_description", "content") or offer_text(job))

with tab_history:
    st.subheader("Décisions ATS validées")
    if read_decisions():
        st.dataframe(read_decisions(), use_container_width=True, hide_index=True)
    else:
        st.info("Aucune décision validée.")
    for heading, rows in (("Candidatures", applications), ("Résultats de matching", matchings)):
        st.subheader(heading)
        if not rows:
            st.info("Aucun résultat.")
        for row in rows:
            with st.expander(f"#{row.get('id', '-')}"):
                st.json(row)