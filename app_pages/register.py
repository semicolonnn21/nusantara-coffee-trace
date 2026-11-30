import streamlit as st

from ui.auth import role_options, render_auth_flow
from utils.state import SessionState

st.title("Register")
st.caption("Pendaftaran akan menunggu persetujuan admin.")
name = st.text_input("Nama", max_chars=80)
role = st.selectbox("Role", role_options(), format_func=lambda item: item.value)
render_auth_flow(purpose="register", key="register_wallet", display_name=name, role=role)
notice = SessionState.get("auth_notice")
if notice:
    st.success(f"Pendaftaran diterima untuk ditinjau admin. Status: {notice.status.value}.")
    SessionState.set("auth_notice", None)
