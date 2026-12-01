import streamlit as st

from ui.auth import render_auth_flow
from services.authorization import current_user

st.title("Masuk")
st.caption("Hubungkan MetaMask dan tanda tangani pesan untuk masuk.")
if current_user():
    st.success("Anda sudah masuk pada sesi browser ini.")
    st.switch_page("app_pages/dashboard.py")
else:
    render_auth_flow(purpose="login", key="login_wallet")
