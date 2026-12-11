
import streamlit as st


def apply_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');

    :root {
        color-scheme: light;
        --primary: #2855B8;
        --primary-hover: #193F94;
        --navy: #14264B;
        --text: #172033;
        --muted: #46536B;
        --background: #F5F8FE;
        --surface: #FFFFFF;
        --border: #CCD6E6;
    }

    /* GLOBAL */
    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background: #F5F8FE !important;
        color: #172033 !important;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
    }

    .main .block-container {
        max-width: 1250px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    /* MAIN TEXT */
    .stApp .main p,
    .stApp .main li,
    .stApp .main label,
    .stApp .main small,
    .stApp .main [data-testid="stCaptionContainer"] {
        color: #172033 !important;
    }

    .stApp .main h1,
    .stApp .main h2,
    .stApp .main h3,
    .stApp .main h4,
    .stApp .main h5,
    .stApp .main h6 {
        color: #14264B !important;
        font-family: 'Manrope', sans-serif;
        font-weight: 800;
    }

    /* SIDEBAR */
    section[data-testid="stSidebar"] {
        background: #EAF0FC !important;
        border-right: 1px solid #CCD6E6 !important;
    }

    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] a,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #172033 !important;
    }

    section[data-testid="stSidebar"] a {
        font-weight: 700;
    }

    .brand {
        font-family: 'Manrope', sans-serif;
        font-size: 1.5rem;
        font-weight: 800;
        color: #14264B !important;
        padding: 1rem 0 .2rem;
    }

    .brand span {
        color: #2855B8 !important;
    }

    .sidebar-caption {
        color: #46536B !important;
        font-size: .78rem;
        margin-bottom: 2rem;
    }

    /* HERO */
    .hero {
        background: linear-gradient(120deg, #14264B, #2855B8);
        border-radius: 22px;
        padding: 2.4rem;
        margin-bottom: 1.8rem;
        box-shadow: 0 8px 25px rgba(20,38,75,.12);
    }

    .stApp .main .hero h1,
    .stApp .main .hero p {
        color: #FFFFFF !important;
    }

    .hero h1 {
        font-size: 2.25rem;
        line-height: 1.3;
    }

    .hero p {
        font-size: 1rem;
        line-height: 1.7;
    }

    .hero-tag {
        display: inline-block;
        background: #DCE8FF;
        color: #14264B !important;
        border-radius: 20px;
        padding: 7px 13px;
        font-size: .78rem;
        font-weight: 800;
    }

    /* SECTION HEADINGS */
    .section-heading {
        color: #14264B !important;
        font-family: 'Manrope', sans-serif;
        font-size: 1.3rem;
        font-weight: 800;
        margin: 1.7rem 0 .3rem;
    }

    .section-subtitle {
        color: #46536B !important;
        font-size: .92rem;
        margin-bottom: 1.2rem;
    }

    /* CARDS */
    .feature-card,
    .step-card,
    .upload-card {
        background: #FFFFFF !important;
        border: 1px solid #CCD6E6;
        border-radius: 17px;
        padding: 1.35rem;
        min-height: 170px;
        box-shadow: 0 4px 14px rgba(20,38,75,.05);
    }

    .stApp .main .feature-card h3,
    .stApp .main .step-card h4 {
        color: #14264B !important;
    }

    .stApp .main .feature-card p,
    .stApp .main .step-card p {
        color: #35435C !important;
        line-height: 1.6;
    }

    .feature-icon {
        background: #E5EDFF;
        border-radius: 12px;
        padding: 10px;
        font-size: 1.4rem;
        margin-bottom: 1rem;
        display: inline-block;
    }

    .step-number {
        color: #2855B8 !important;
        font-weight: 800;
    }

    .info-strip {
        background: #E7EEFF;
        border: 1px solid #B8CAEF;
        border-radius: 14px;
        padding: 1rem;
        color: #172F65 !important;
    }

    /* INPUTS */
    .stTextInput input,
    .stTextArea textarea,
    .stNumberInput input {
        background: #FFFFFF !important;
        color: #172033 !important;
        -webkit-text-fill-color: #172033 !important;
        border: 1px solid #AAB8CE !important;
        border-radius: 9px !important;
        opacity: 1 !important;
    }

    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder {
        color: #59677D !important;
        -webkit-text-fill-color: #59677D !important;
        opacity: 1 !important;
    }

    /* INPUT LABELS */
    .stTextInput label,
    .stTextArea label,
    .stSelectbox label,
    .stMultiSelect label,
    .stNumberInput label,
    .stFileUploader label {
        color: #172033 !important;
        font-weight: 700 !important;
    }

    /* OCR TEXT AREA */
    .stTextArea textarea,
    .stTextArea textarea:disabled {
        background: #FFFFFF !important;
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
        opacity: 1 !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: 14px !important;
        line-height: 1.7 !important;
        border: 1px solid #AAB8CE !important;
    }

    /* EXTRACTED TEXT / CODE */
    [data-testid="stText"],
    [data-testid="stText"] *,
    .stCode,
    .stCode *,
    .stCode pre,
    pre {
        background-color: #FFFFFF !important;
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
        opacity: 1 !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: 14px !important;
        line-height: 1.7 !important;
    }

    /* SELECTBOX */
    .stSelectbox div[data-baseweb="select"] > div,
    .stMultiSelect div[data-baseweb="select"] > div {
        background: #FFFFFF !important;
        color: #172033 !important;
        border: 1px solid #AAB8CE !important;
    }

    .stSelectbox [data-baseweb="select"] *,
    .stMultiSelect [data-baseweb="select"] * {
        color: #172033 !important;
        -webkit-text-fill-color: #172033 !important;
    }

    /* DROPDOWN MENU */
    [data-baseweb="popover"],
    [data-baseweb="menu"],
    [data-baseweb="menu"] ul {
        background: #FFFFFF !important;
    }

    [data-baseweb="menu"] li {
        background: #FFFFFF !important;
        color: #172033 !important;
    }

    [data-baseweb="menu"] li:hover {
        background: #EAF0FC !important;
    }

    /* FILE UPLOADER */
    [data-testid="stFileUploader"] {
        background: #FFFFFF !important;
        border: 2px dashed #7898D6 !important;
        border-radius: 14px;
        padding: 1rem;
    }

    [data-testid="stFileUploader"] section {
        background: #FFFFFF !important;
    }

    [data-testid="stFileUploader"] p,
    [data-testid="stFileUploader"] span,
    [data-testid="stFileUploader"] small,
    [data-testid="stFileUploader"] button {
        color: #172033 !important;
    }

    /* BUTTONS */
    .stApp .stButton > button,
    .stApp .stFormSubmitButton > button,
    .stApp .stLinkButton > a {
        background: #2855B8 !important;
        color: #FFFFFF !important;
        border: 1px solid #2855B8 !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        min-height: 42px;
    }

    .stApp .stButton > button *,
    .stApp .stFormSubmitButton > button *,
    .stApp .stLinkButton > a * {
        color: #FFFFFF !important;
    }

    .stApp .stButton > button:hover,
    .stApp .stFormSubmitButton > button:hover {
        background: #193F94 !important;
        border-color: #193F94 !important;
    }

    /* METRICS */
    [data-testid="stMetric"] {
        background: #FFFFFF !important;
        border: 1px solid #CCD6E6 !important;
        border-radius: 13px;
        padding: 1rem;
    }

    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] *,
    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] * {
        color: #14264B !important;
    }

    /* SUCCESS MESSAGES */
    [data-testid="stAlert"][data-alert-type="success"] {
        background: #17633B !important;
        border: 1px solid #17633B !important;
        border-radius: 10px !important;
    }

    [data-testid="stAlert"][data-alert-type="success"] p,
    [data-testid="stAlert"][data-alert-type="success"] span,
    [data-testid="stAlert"][data-alert-type="success"] div,
    [data-testid="stAlert"][data-alert-type="success"] svg {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        opacity: 1 !important;
    }

    /* OTHER ALERTS */
    [data-testid="stAlert"]:not([data-alert-type="success"]) {
        background: #FFFFFF !important;
        border: 1px solid #CCD6E6 !important;
        border-radius: 10px !important;
    }

    [data-testid="stAlert"]:not([data-alert-type="success"]) p,
    [data-testid="stAlert"]:not([data-alert-type="success"]) span,
    [data-testid="stAlert"]:not([data-alert-type="success"]) div {
        color: #172033 !important;
    }

    /* EXPANDERS */
    [data-testid="stExpander"] {
        background: #FFFFFF !important;
        border: 1px solid #CCD6E6 !important;
        border-radius: 11px;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] p,
    [data-testid="stExpander"] span {
        color: #172033 !important;
    }

    /* METRICS AND CONTAINERS */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF !important;
        border-color: #CCD6E6 !important;
        border-radius: 12px;
    }

    /* PROGRESS */
    [data-testid="stProgressBar"] {
        background: #DFE7F5 !important;
    }

    /* LINKS */
    .stApp .main a {
        color: #204A9C !important;
        font-weight: 600;
    }

    /* TABS */
    .stTabs [data-baseweb="tab"] {
        color: #35435C !important;
    }

    .stTabs [aria-selected="true"] {
        color: #204A9C !important;
    }

    /* TABLES */
    [data-testid="stDataFrame"] {
        border: 1px solid #CCD6E6;
        border-radius: 10px;
    }

    /* DIVIDER */
    hr {
        border-color: #CCD6E6 !important;
    }

    /* FOOTER */
    .footer {
        color: #46536B !important;
        text-align: center;
        font-size: .8rem;
        padding-top: 2rem;
    }

    </style>
    """, unsafe_allow_html=True)


def sidebar_brand():
    with st.sidebar:
        st.markdown(
            '<div class="brand">SMART<span>CV</span></div>'
            '<p class="sidebar-caption">ANALYZER · YOUR CAREER, SMARTER</p>',
            unsafe_allow_html=True,
        )
        st.divider()
