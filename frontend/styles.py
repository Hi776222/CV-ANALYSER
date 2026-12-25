import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

.stApp, .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
.stApp input, .stApp textarea, .stApp button {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}
.stApp {
    background: radial-gradient(900px 500px at 100% 0%, #E3E9FF 0%, transparent 60%), #F4F6FB;
    color: #14213D;
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1120px; padding-top: 3.5rem; }
.stApp h1 { font-weight: 800; letter-spacing: -0.03em; color: #14213D; }
.stApp h2, .stApp h3 { font-weight: 700; letter-spacing: -0.015em; color: #14213D; }

/* Sidebar */
[data-testid="stSidebar"] { background: #101B3D; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span { color: #DCE4FF; }
[data-testid="stSidebarNav"] a { border-radius: 10px; padding: .55rem .8rem; margin-bottom: 4px; }
[data-testid="stSidebarNav"] a:hover { background: rgba(255,255,255,.08); }
[data-testid="stSidebarNav"] a[aria-current="page"] { background: #2449D8; }
[data-testid="stSidebarNav"] li:first-child a span { font-size: 0; }
[data-testid="stSidebarNav"] li:first-child a span::after { content: "Accueil"; font-size: 1rem; }
.brand { display: flex; gap: 12px; align-items: center; padding: 4px 0 18px; }
.brand-logo {
    width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center;
    background: linear-gradient(135deg, #3B6BFF, #19C39C); font-weight: 800;
}
.brand b { color: #FFF; display: block; }
.brand small { color: #9DADD8; }
[data-testid="stSidebar"] .stButton > button {
    background: transparent !important; border: 1px solid #3A4A7A !important;
}

/* Forms and fields */
[data-testid="stForm"] {
    background: #FFF; border: 1px solid #E1E6F2; border-radius: 20px;
    padding: 1.6rem; box-shadow: 0 18px 45px rgba(36,73,216,.09);
}
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
    background: #F7F9FD !important; border: 1px solid #D5DCEB !important;
    border-radius: 12px !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within {
    border-color: #2449D8 !important; box-shadow: 0 0 0 3px rgba(36,73,216,.15);
}
[data-baseweb="base-input"], [data-baseweb="input"] input, [data-baseweb="textarea"] textarea,
[data-baseweb="input"] button {
    background: transparent !important; color: #14213D !important;
}

/* Buttons */
.stButton > button, .stFormSubmitButton > button, .stLinkButton > a {
    background: #2449D8 !important; border: 0 !important; border-radius: 12px !important;
    min-height: 2.9rem; font-weight: 700 !important;
}
.stButton > button *, .stFormSubmitButton > button *, .stLinkButton > a * { color: #FFF !important; }
.stButton > button:hover, .stFormSubmitButton > button:hover, .stLinkButton > a:hover {
    background: #1A36A8 !important;
}

/* Tabs: large and clearly visible */
.stApp [role="tablist"] { background: #E6EBF8; padding: 6px; border-radius: 14px; gap: 6px; }
.stApp [role="tab"] {
    flex: 1; justify-content: center; height: 46px; border-radius: 10px; margin: 0;
}
.stApp [role="tab"] p { font-weight: 700; font-size: 1rem; color: #43507A; }
.stApp [role="tab"][aria-selected="true"] { background: #2449D8; }
.stApp [role="tab"][aria-selected="true"] p { color: #FFF; }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none; }

/* Navigation cards */
.stApp [data-testid="stPageLink"] a {
    background: #FFF; border: 1px solid #E1E6F2; border-radius: 16px;
    padding: 1.15rem 1.25rem; box-shadow: 0 6px 18px rgba(20,33,61,.05);
}
.stApp [data-testid="stPageLink"] a:hover { border-color: #2449D8; background: #EEF2FF; }
.stApp [data-testid="stPageLink"] p { font-weight: 700; color: #14213D; }

/* Metrics, expanders, uploader, progress */
[data-testid="stMetric"] {
    background: #FFF; border: 1px solid #E1E6F2; border-radius: 16px; padding: 1rem 1.2rem;
}
[data-testid="stMetricValue"] { font-size: 1.55rem; font-weight: 800; color: #2449D8; }
[data-testid="stExpander"] details { background: #FFF; border-radius: 14px; border-color: #E1E6F2; }
[data-testid="stFileUploaderDropzone"] {
    background: #FFF; border: 2px dashed #9AAEF0; border-radius: 18px; padding: 1.8rem;
}
.section-heading { font-size: 1.35rem; font-weight: 800; margin: 1.2rem 0 .4rem; }
.section-subtitle, .footer { color: #5B678A; margin-bottom: .8rem; }

/* Login hero */
.hero {
    background: linear-gradient(155deg, #101B3D, #2449D8); border-radius: 24px;
    padding: 2.4rem 2.2rem; min-height: 520px;
}
.stApp .hero h1 { color: #FFF; font-size: 2.3rem; line-height: 1.15; }
.stApp .hero p { color: #D5DEFF; }
.scan { background: #FFF; border-radius: 16px; padding: 1.2rem; margin-top: 2rem; }
.scan i { display: block; height: 8px; border-radius: 8px; background: #E3E8F5; margin-bottom: 10px; }
.scan span {
    display: inline-block; background: #DDF7EE; color: #08735A; border-radius: 20px;
    padding: 5px 12px; margin: 6px 6px 0 0; font-size: .82rem; font-weight: 700;
}
@media (max-width: 800px) { .hero { min-height: auto; } .scan { display: none; } }
.stApp .stButton > button:disabled {
    background: #C5CBDA !important;
    cursor: not-allowed;
}
</style>
"""


def apply_styles():
    st.markdown(CSS, unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown(
        '<div class="brand"><div class="brand-logo">CV</div>'
        '<div><b>Smart CV Analyzer</b><small>Your career, smarter</small></div></div>',
        unsafe_allow_html=True,
    )