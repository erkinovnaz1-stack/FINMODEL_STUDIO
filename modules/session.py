"""Session state, shared styling and navigation helpers for the Streamlit interface."""
import streamlit as st

from modules.scenario_analysis import DEFAULT_SCENARIOS
from modules.validation import ValidationResult

PAGE_WELCOME = "app.py"
PAGE_BUSINESS = "pages/1_Business_Information.py"
PAGE_REVIEW = "pages/2_Assumptions_Review.py"
PAGE_MODEL = "pages/3_Financial_Model.py"

_DEFAULTS = {
    "mode": "Basic",
    "assumptions": None,
    "model": None,
    "scenarios": None,
    "scenario_adjustments": list(DEFAULT_SCENARIOS),
}

_CSS = """
<style>
.stApp { background-color: #FAFAFD; }
h1, h2, h3 { color: #3B1F63; font-weight: 600; }
div[data-testid="stMetric"] {
    background: #FFFFFF; border: 1px solid #E3E1EA; border-radius: 8px; padding: 12px 16px;
}
.stButton > button[kind="primary"] { background-color: #5B2C8F; border-color: #5B2C8F; }
.fm-note { color: #5C5870; font-size: 0.9rem; }
</style>
"""


def init_state() -> None:
    for key, value in _DEFAULTS.items():
        st.session_state.setdefault(key, value)


def apply_theme() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    st.sidebar.markdown("**FinModel Studio**")
    st.sidebar.caption(f"Mode: {st.session_state['mode']} · Currency: KZT")


def reset_review_widgets() -> None:
    """Forget cached review-page widget values so a rebuilt assumption set is shown."""
    for key in [k for k in st.session_state.keys() if str(k).startswith("review_")]:
        del st.session_state[key]


def show_validation(result: ValidationResult) -> None:
    for message in result.errors:
        st.error(message)
    for message in result.warnings:
        st.warning(message)
    if result.is_valid and not result.warnings:
        st.success("All assumptions are valid.")
