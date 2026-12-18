"""Shared visual treatment for the functional Streamlit application."""

import streamlit as st


def inject_theme() -> None:
    """Apply the Compass visual language without changing app behavior."""
    st.markdown(
        """
        <style>
        :root { --compass-ink:#18231c; --compass-muted:#627168;
          --compass-paper:#fff9ed; --compass-canvas:#e7e6dc;
          --compass-green:#315942; --compass-mint:#c9d9bf;
          --compass-gold:#c79a35; --compass-line:#aeb7b2; }
        .stApp { background:radial-gradient(circle at 10% 0,#f4f0e6 0,transparent 28%),var(--compass-canvas); color:var(--compass-ink); }
        [data-testid="stAppViewContainer"] > .main { background:var(--compass-paper); max-width:1500px; margin:auto; border-left:1px solid var(--compass-line); border-right:1px solid var(--compass-line); }
        [data-testid="stHeader"] { background:transparent; }
        [data-testid="stSidebar"] { background:linear-gradient(160deg,#20251f,#101611); border-right:4px double var(--compass-gold); }
        [data-testid="stSidebar"] * { color:#fff9ed; }
        h1,h2,h3 { color:var(--compass-ink); font-family:"Iowan Old Style","Palatino Linotype",Georgia,serif; letter-spacing:-.02em; }
        h1 { font-size:2.35rem; }
        [data-testid="stCaptionContainer"] { color:var(--compass-muted); }
        [data-testid="stMetric"] { background:var(--compass-paper); border:1px solid var(--compass-line); border-radius:10px; padding:16px; box-shadow:0 2px 0 #31594218; }
        [data-testid="stMetricValue"] { color:var(--compass-green); }
        [data-testid="stVerticalBlockBorderWrapper"] { border-color:var(--compass-line); border-radius:10px; }
        .stButton > button, .stFormSubmitButton > button { background:var(--compass-green); color:#fff9ed; border:1px solid #18231c; border-radius:7px; min-height:40px; font-weight:600; }
        .stButton > button:hover, .stFormSubmitButton > button:hover { background:#18231c; color:#fff9ed; border-color:var(--compass-gold); }
        .stButton > button:focus-visible, .stFormSubmitButton > button:focus-visible,
        input:focus-visible, textarea:focus-visible, [role="radiogroup"]:focus-visible { outline:3px solid var(--compass-gold); outline-offset:3px; }
        [data-baseweb="tab-list"] { gap:8px; border-bottom:1px solid var(--compass-line); }
        [data-baseweb="tab"] { color:var(--compass-muted); font-weight:600; }
        [aria-selected="true"] { color:var(--compass-green) !important; }
        [data-testid="stAlert"] { border-radius:10px; border-left-width:4px; }
        @media (max-width: 700px) { h1 { font-size:1.8rem; } [data-testid="stAppViewContainer"] > .main { border:0; } }
        @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration:.001ms !important; transition-duration:.001ms !important; scroll-behavior:auto !important; } }
        </style>
        """,
        unsafe_allow_html=True,
    )
