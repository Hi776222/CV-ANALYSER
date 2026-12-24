
import streamlit as st


def apply_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');

    :root {
        color-scheme: light;
        --navy: #14264B;
        --navy-light: #203B70;
        --blue: #315FEA;
        --violet: #7047D7;
        --text: #111827;
        --muted: #374151;
        --background: #EDF2FC;
        --surface: #FFFFFF;
        --border: #C5D1E8;
    }

    /* GLOBAL BACKGROUND */
    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif !important;
    }

    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        background: #EDF2FC !important;
        color: #111827 !important;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
    }

    .main .block-container {
        max-width: 1250px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    /* LIGHT BACKGROUND = BLACK TEXT */
    .stApp .main p,
    .stApp .main li,
    .stApp .main label,
    .stApp .main small,
    .stApp .main span,
    .stApp .main [data-testid="stCaptionContainer"],
    .stApp .main [data-testid="stMarkdownContainer"] {
        color: #111827;
    }

    .stApp .main h1,
    .stApp .main h2,
    .stApp .main h3,
    .stApp .main h4,
    .stApp .main h5,
    .stApp .main h6 {
        color: #14264B !important;
        font-family: 'Manrope', sans-serif !important;
        font-weight: 800 !important;
    }

    /* SIDEBAR: DARK = WHITE TEXT */
    section[data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #14264B 0%,
            #203B70 65%,
            #352C70 100%
        ) !important;
        border-right: 1px solid #344775 !important;
    }

    section[data-testid="stSidebar"] * {
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] a {
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }

    section[data-testid="stSidebar"] hr {
        border-color: #64749B !important;
    }

    .brand {
        font-family: 'Manrope', sans-serif;
        font-size: 1.5rem;
        font-weight: 800;
        color: #FFFFFF !important;
        padding: 1rem 0 .2rem;
    }

    .brand span {
        color: #A9C2FF !important;
    }

    .sidebar-caption {
        color: #E0E8FF !important;
        font-size: .78rem;
        margin-bottom: 2rem;
    }

    /* HERO: DARK = WHITE TEXT */
    .hero {
        background: linear-gradient(
            120deg,
            #14264B,
            #315FEA,
            #7047D7
        ) !important;
        border-radius: 22px;
        padding: 2.4rem;
        margin-bottom: 1.8rem;
        box-shadow: 0 8px 25px rgba(20,38,75,.20);
    }

    .hero h1,
    .hero h2,
    .hero h3,
    .hero p,
    .hero span {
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
        background: #FFFFFF !important;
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
        color: #111827 !important;
        font-size: .92rem;
        margin-bottom: 1.2rem;
    }

    /* CARDS: WHITE = BLACK TEXT */
    .feature-card,
    .step-card,
    .upload-card {
        background: #FFFFFF !important;
        border: 1px solid #C5D1E8 !important;
        border-top: 4px solid #315FEA !important;
        border-radius: 17px;
        padding: 1.35rem;
        min-height: 170px;
        box-shadow: 0 5px 16px rgba(35,65,130,.10);
        color: #111827 !important;
    }

    .feature-card *,
    .step-card *,
    .upload-card * {
        color: #111827 !important;
    }

    .feature-card h3,
    .step-card h4 {
        color: #14264B !important;
    }

    .feature-icon {
        background: #E0E9FF !important;
        color: #2448C7 !important;
        border-radius: 12px;
        padding: 10px;
        font-size: 1.4rem;
        margin-bottom: 1rem;
        display: inline-block;
    }

    .step-number {
        color: #7047D7 !important;
        font-weight: 800;
    }

    .info-strip {
        background: #E1E9FF !important;
        border: 1px solid #AFC3F5;
        border-left: 5px solid #315FEA;
        border-radius: 14px;
        padding: 1rem;
        color: #111827 !important;
    }

    .info-strip * {
        color: #111827 !important;
    }

    /* INPUTS: WHITE = BLACK TEXT */
    .stTextInput input,
    .stTextArea textarea,
    .stNumberInput input,
    .stDateInput input {
        background: #FFFFFF !important;
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
        border: 1px solid #899BB9 !important;
        border-radius: 9px !important;
        opacity: 1 !important;
    }

    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder {
        color: #59677D !important;
        -webkit-text-fill-color: #59677D !important;
        opacity: 1 !important;
    }

    .stTextInput label,
    .stTextArea label,
    .stSelectbox label,
    .stMultiSelect label,
    .stNumberInput label,
    .stDateInput label,
    .stFileUploader label {
        color: #111827 !important;
        font-weight: 700 !important;
    }

    /* OCR TEXT */
    .stTextArea textarea,
    .stTextArea textarea:disabled {
        background: #FFFFFF !important;
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
        opacity: 1 !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: 14px !important;
        line-height: 1.7 !important;
        border: 1px solid #899BB9 !important;
    }

    /* CODE AND EXTRACTED TEXT */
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
        color: #111827 !important;
        border: 1px solid #899BB9 !important;
    }

    .stSelectbox [data-baseweb="select"] *,
    .stMultiSelect [data-baseweb="select"] * {
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
    }

    /* DROPDOWN */
    [data-baseweb="popover"],
    [data-baseweb="menu"],
    [data-baseweb="menu"] ul {
        background: #FFFFFF !important;
    }

    [data-baseweb="menu"] li,
    [data-baseweb="menu"] li * {
        background: #FFFFFF !important;
        color: #111827 !important;
    }

    [data-baseweb="menu"] li:hover {
        background: #E1E9FF !important;
    }

    /* FILE UPLOADER */
    [data-testid="stFileUploader"] {
        background: #FFFFFF !important;
        border: 2px dashed #547CE0 !important;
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
        color: #111827 !important;
    }

    /* BUTTONS: BLUE/VIOLET = WHITE TEXT */
    .stApp .stButton > button,
    .stApp .stFormSubmitButton > button,
    .stApp .stLinkButton > a,
    .stApp [data-testid="stPageLink"] a {
        background: linear-gradient(
            110deg,
            #315FEA,
            #7047D7
        ) !important;
        color: #FFFFFF !important;
        border: 1px solid #315FEA !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        min-height: 42px;
    }

    .stApp .stButton > button *,
    .stApp .stFormSubmitButton > button *,
    .stApp .stLinkButton > a *,
    .stApp [data-testid="stPageLink"] a * {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }

    .stApp .stButton > button:hover,
    .stApp .stFormSubmitButton > button:hover,
    .stApp .stLinkButton > a:hover {
        background: #2448C7 !important;
        border-color: #2448C7 !important;
    }

    /* METRICS: WHITE = BLACK TEXT */
    [data-testid="stMetric"] {
        background: #FFFFFF !important;
        border: 1px solid #C5D1E8 !important;
        border-left: 4px solid #315FEA !important;
        border-radius: 13px;
        padding: 1rem;
        box-shadow: 0 4px 12px rgba(35,65,130,.07);
    }

    [data-testid="stMetric"] * {
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
    }

    /* SUCCESS ALERT: DARK GREEN = WHITE TEXT */
    [data-testid="stAlert"][data-alert-type="success"] {
        background: #17633B !important;
        border: 1px solid #17633B !important;
        border-radius: 10px !important;
    }

    [data-testid="stAlert"][data-alert-type="success"] * {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }

    /* OTHER ALERTS: LIGHT = BLACK TEXT */
    [data-testid="stAlert"]:not([data-alert-type="success"]) {
        background: #FFFFFF !important;
        border: 1px solid #C5D1E8 !important;
        border-radius: 10px !important;
    }

    [data-testid="stAlert"]:not([data-alert-type="success"]) * {
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
    }

    /* EXPANDERS */
    [data-testid="stExpander"] {
        background: #FFFFFF !important;
        border: 1px solid #C5D1E8 !important;
        border-radius: 11px;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] p,
    [data-testid="stExpander"] span {
        color: #111827 !important;
    }

    /* CONTAINERS */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF !important;
        border-color: #C5D1E8 !important;
        border-radius: 12px;
    }

    /* PROGRESS */
    [data-testid="stProgressBar"] {
        background: #DFE7F5 !important;
    }

    /* LINKS */
    .stApp .main a {
        color: #2448C7 !important;
        font-weight: 700;
    }

    /* TABS */
    .stTabs [data-baseweb="tab"] {
        color: #111827 !important;
        font-weight: 700 !important;
    }

    .stTabs [aria-selected="true"] {
        color: #2448C7 !important;
    }

    /* TABLES */
    [data-testid="stDataFrame"] {
        background: #FFFFFF !important;
        border: 1px solid #C5D1E8;
        border-radius: 10px;
    }

    /* CHECKBOX AND RADIO */
    .stCheckbox label,
    .stRadio label,
    .stToggle label {
        color: #111827 !important;
    }

    /* DIVIDER */
    hr {
        border-color: #C5D1E8 !important;
    }

    /* FOOTER */
    .footer {
        color: #111827 !important;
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
