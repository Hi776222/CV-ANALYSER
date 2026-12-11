import streamlit as st
from styles import apply_styles, sidebar_brand

st.set_page_config(
    page_title="Smart CV Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_styles()
sidebar_brand()

st.markdown("""
<div class="hero">
    <span class="hero-tag">AI-POWERED CAREER PLATFORM</span>
    <h1>Build your future.<br>Start with your CV.</h1>
    <p>
        Analysez votre CV, découvrez vos compétences et trouvez les opportunités
        professionnelles qui correspondent réellement à votre profil.
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="section-heading">Votre espace intelligent</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-subtitle">Tous les outils nécessaires pour avancer dans votre carrière.</div>',
    unsafe_allow_html=True
)

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📄</div>
        <h3>Analyse de CV</h3>
        <p>Importez votre CV et extrayez automatiquement les informations et compétences importantes.</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">🧠</div>
        <h3>Analyse des compétences</h3>
        <p>Découvrez vos compétences techniques et transversales grâce à notre moteur d'analyse.</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">🎯</div>
        <h3>Matching intelligent</h3>
        <p>Identifiez les offres d'emploi et de stage adaptées à votre profil.</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown('<div class="section-heading">Comment ça marche ?</div>', unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown("""
    <div class="step-card">
        <div class="step-number">ÉTAPE 01</div>
        <h4>Importez votre CV</h4>
        <p>Ajoutez votre document au format PDF, DOCX ou image.</p>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="step-card">
        <div class="step-number">ÉTAPE 02</div>
        <h4>Découvrez votre profil</h4>
        <p>Consultez les compétences détectées et les informations extraites.</p>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown("""
    <div class="step-card">
        <div class="step-number">ÉTAPE 03</div>
        <h4>Trouvez votre opportunité</h4>
        <p>Explorez les offres et découvrez votre score de correspondance.</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("""
<div class="info-strip">
    ✨ <b>Smart CV Analyzer</b> — Une plateforme conçue pour faciliter
    la rencontre entre les talents et les opportunités professionnelles.
</div>
<div class="footer">
    SMART CV ANALYZER · AI & DATA · 2026
</div>
""", unsafe_allow_html=True)
