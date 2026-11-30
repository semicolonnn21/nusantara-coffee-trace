import streamlit as st

from config.constants import APP_NAME, ASSETS_DIR


def configure_page() -> None:
    st.set_page_config(
        page_title=f"{APP_NAME} · Blockchain Traceability",
        page_icon=str(ASSETS_DIR / "favicon.svg"),
        layout="wide",
        initial_sidebar_state="expanded",
    )
