"""CV adapté à une offre, avec une mise en page professionnelle."""
import json
import os
import re
from io import BytesIO

import requests
import streamlit as st
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from services.cv_advisor import GROQ_URL, MODEL, _hide_contacts

NAVY = RGBColor(0x14, 0x2A, 0x5C)
GREY = RGBColor(0x55, 0x5F, 0x73)

PROMPT = """Tu réécris un CV pour l'adapter à une offre d'emploi.
Règle absolue : n'ajoute aucune compétence, tâche, outil, expérience, diplôme, titre de poste,
date ou chiffre absent du CV. Ne recopie jamais les missions de l'offre comme si le candidat
les avait faites. Tu peux corriger, reformuler brièvement, réorganiser et mettre en avant.
Garde le titre exact de chaque poste. Vise une page A4 : profil de 3 lignes, 3 puces au plus
par expérience, expériences de la plus récente à la plus ancienne.
Réponds en JSON : {"cv": "..."}. Format strict du texte :
# Prénom Nom
> Titre professionnel court
## Profil
## Compétences
- Catégorie : élément, élément
## Expérience professionnelle
### Poste, Entreprise, Ville | MM/AAAA
- action réalisée
## Projets
## Formation
### Diplôme, Établissement | AAAA
## Langues
## Centres d'intérêt
N'écris ni email ni téléphone. Omets toute section sans contenu dans le CV."""


def adapt_cv(cv_text, offer):
    response = requests.post(
        GROQ_URL,
        headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
        json={
            "model": MODEL,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": f"Offre :\n{offer}\n\nCV :\n{_hide_contacts(cv_text)}"},
            ],
        },
        timeout=300,
    )
    response.raise_for_status()
    text = json.loads(response.json()["choices"][0]["message"]["content"])["cv"]
    # Coordonnées ajoutées localement, sans passer par l'IA
    found = re.findall(r"[\w.+-]+@[\w-]+\.\w+|\+?\d[\d .-]{7,}\d", cv_text)
    contacts = [c.strip() for c in dict.fromkeys(found)
                if "@" in c or len(re.sub(r"\D", "", c)) >= 10]
    if contacts:
        lines = text.split("\n")
        position = next((i + 1 for i, l in enumerate(lines) if l.startswith(("> ", "# "))), 0)
        if position < len(lines) and lines[position].startswith("> "):
            position += 1
        lines.insert(position, "@ " + "  |  ".join(contacts))
        text = "\n".join(lines)
    return text


def _paragraph(document, text="", size=10.5, color=None, bold=False, after=2, before=0, center=False):
    p = document.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(before)
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if text:
        run = p.add_run(text)
        run.font.size, run.bold = Pt(size), bold
        if color is not None:
            run.font.color.rgb = color
    return p


def _underline(paragraph):
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, value in (("val", "single"), ("sz", "8"), ("space", "2"), ("color", "142A5C")):
        bottom.set(qn(f"w:{key}"), value)
    border.append(bottom)
    paragraph._p.get_or_add_pPr().insert_element_before(border, "w:spacing", "w:jc", "w:rPr")


def to_docx(text):
    document = Document()
    page = document.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(1.8)
    page.top_margin = page.bottom_margin = Cm(1.4)
    normal = document.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(10.5)

    for line in (l.strip().replace("**", "") for l in text.split("\n")):
        if not line:
            continue
        if line.startswith("### "):
            title, _, date = line[4:].partition("|")
            p = _paragraph(document, title.strip(), bold=True, before=4, after=1)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(17.4), WD_TAB_ALIGNMENT.RIGHT)
            p.paragraph_format.keep_with_next = True
            if date.strip():
                p.add_run("\t" + date.strip()).font.color.rgb = GREY
        elif line.startswith("## "):
            p = _paragraph(document, line[3:].upper(), 11.5, NAVY, True, after=4, before=9)
            p.paragraph_format.keep_with_next = True
            _underline(p)
        elif line.startswith("# "):
            _paragraph(document, line[2:], 24, NAVY, True, center=True)
        elif line.startswith("> "):
            _paragraph(document, line[2:], 12.5, GREY, center=True)
        elif line.startswith("@ "):
            _paragraph(document, line[2:], 9.5, GREY, center=True)
        elif line.startswith("- "):
            p = document.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(1)
            head, sep, rest = line[2:].partition(" : ")
            p.add_run(head + sep).bold = bool(sep)
            p.add_run(rest)
        else:
            _paragraph(document, line)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def show_adapted_cv(cv_result, item, index, consent):
    key = f'cvpro_{cv_result.get("id")}_{item.get("job_id") or index}'
    original = cv_result.get("extracted_text") or ""
    offer = f'{item.get("job_title", "")}\n{(item.get("description") or "")[:3000]}'

    if st.button("📝 Générer mon CV adapté à cette offre", key=f"btn_{key}",
                 use_container_width=True, disabled=not consent):
        try:
            with st.spinner("Adaptation de votre CV..."):
                st.session_state[key] = adapt_cv(original, offer)
        except (requests.RequestException, ValueError, KeyError, TypeError):
            st.error("Adaptation impossible. Vérifiez la clé GROQ_API_KEY et réessayez.")

    if key in st.session_state:
        text = st.text_area("Relisez et corrigez avant de télécharger", key=key, height=450)
        words = lambda value: set(re.findall(r"[a-zà-ÿ+#]{5,}", value.lower()))
        suspects = sorted((words(text) & words(offer)) - words(original))
        if suspects:
            st.warning("Mots venus de l'offre et absents de votre CV, à vérifier : "
                       + ", ".join(suspects))
        st.download_button("Télécharger en Word", to_docx(text), file_name="CV_adapte.docx",
                           key=f"dl_{key}", use_container_width=True)