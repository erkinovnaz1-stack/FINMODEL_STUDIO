"""Page 2: review, edit and accept every assumption before the model is generated."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from modules.assumptions import (CATEGORY_ORDER, FIELD_SPECS, KIND_ENTERED, get_value, set_source,
                                 set_value, source_of)
from modules.session import PAGE_BUSINESS, PAGE_MODEL, apply_theme, init_state, show_validation
from modules.validation import validate_assumptions

st.set_page_config(page_title="Assumptions review · FinModel Studio", layout="wide")
init_state()
apply_theme()

st.title("Assumptions review")
a = st.session_state["assumptions"]
if a is None:
    st.info("No assumptions yet. Start with business information.")
    if st.button("Go to business information", type="primary"):
        st.switch_page(PAGE_BUSINESS)
    st.stop()

st.caption("Each value shows how it was obtained. Edit any value, then save. Nothing is changed without you saving.")


def widget_key(path: str) -> str:
    return "review_" + path.replace(".", "_")


def _to_widget(spec, value):
    if spec.unit == "pct":
        return float(value) * 100
    if spec.unit == "years":
        return int(value)
    return float(value)


def _from_widget(spec, raw):
    if spec.unit == "pct":
        return float(raw) / 100
    if spec.unit == "years":
        return int(raw)
    return float(raw)


def render_field(spec):
    key = widget_key(spec.path)
    current = get_value(a, spec.path)
    if key not in st.session_state:
        st.session_state[key] = _to_widget(spec, current)
    if spec.unit == "pct":
        st.number_input(spec.label, step=0.5, format="%.2f", key=key, min_value=-100.0,
                        max_value=1000.0, help=spec.help)
    elif spec.unit == "years":
        st.number_input(spec.label, step=1, min_value=0, max_value=50, key=key, help=spec.help)
    elif spec.unit == "days":
        st.number_input(spec.label, step=1.0, format="%.0f", min_value=0.0, max_value=365.0, key=key, help=spec.help)
    else:
        st.number_input(spec.label, step=100000.0, format="%.0f", min_value=0.0, key=key, help=spec.help)
    src = source_of(a, spec.path)
    st.caption(f"**{src.get('kind', '')}**. Source: {src.get('source', '')}. {src.get('explanation', '')}")


mode = st.session_state["mode"]
with st.form("review_form"):
    for category in CATEGORY_ORDER:
        specs = [s for s in FIELD_SPECS if s.category == category]
        if not specs:
            continue
        st.subheader(category)
        basic = [s for s in specs if not s.advanced]
        advanced = [s for s in specs if s.advanced]
        for spec in basic:
            render_field(spec)
        if advanced:
            with st.expander(f"Advanced parameters: {category.lower()}", expanded=(mode == "Advanced")):
                for spec in advanced:
                    render_field(spec)
    saved = st.form_submit_button("Save assumptions", type="primary")

if saved:
    for spec in FIELD_SPECS:
        new_value = _from_widget(spec, st.session_state[widget_key(spec.path)])
        old_value = get_value(a, spec.path)
        if not math.isclose(float(new_value), float(old_value), rel_tol=1e-9, abs_tol=1e-9):
            set_value(a, spec.path, new_value)
            explanation = source_of(a, spec.path).get("explanation", "")
            set_source(a, spec.path, KIND_ENTERED, "Edited in assumptions review", explanation)
    st.session_state["model"] = None
    st.session_state["scenarios"] = None

st.subheader("Validation")
result = validate_assumptions(a)
show_validation(result)

col_a, col_b = st.columns([1, 3])
if col_a.button("Generate financial model", type="primary", disabled=not result.is_valid):
    st.switch_page(PAGE_MODEL)
col_b.caption("Generation is blocked while there are errors. Warnings do not block it, but read them first.")
