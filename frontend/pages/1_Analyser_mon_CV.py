import streamlit as st

st.title("Analyser mon CV")
st.caption("Import PDF, DOCX ou image — traitement à connecter au backend.")
st.file_uploader("Importer votre CV", type=["pdf", "docx", "png", "jpg", "jpeg"])
