import streamlit as st

from ui.auth import role_options, render_auth_flow
from utils.state import SessionState

st.title("Daftar")
st.caption("Pendaftaran akan menunggu persetujuan admin.")
name = st.text_input("Nama", max_chars=80)
role_labels = {
    "Farmer": "Petani",
    "Processor": "Pengolah",
    "Warehouse": "Gudang",
    "Retailer": "Retailer",
}
role = st.selectbox("Role", role_options(), format_func=lambda item: role_labels.get(item.value, item.value))
render_auth_flow(purpose="register", key="register_wallet", display_name=name, role=role)
notice = SessionState.get("auth_notice")
if notice:
    status_labels = {"pending": "menunggu", "approved": "disetujui", "rejected": "ditolak", "revoked": "dicabut"}
    st.success(f"Pendaftaran diterima untuk ditinjau admin. Status: {status_labels.get(notice.status.value, notice.status.value)}.")
    SessionState.set("auth_notice", None)
