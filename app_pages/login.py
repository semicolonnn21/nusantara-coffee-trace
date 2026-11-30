import streamlit as st

from ui.auth import render_auth_flow
from utils.state import SessionState

st.title("Login")
st.caption("Hubungkan MetaMask dan tandatangani challenge untuk masuk.")
if SessionState.get_auth_user():
    st.success("Anda sudah login pada sesi browser ini.")
else:
    render_auth_flow(purpose="login", key="login_wallet")
