import streamlit as st

from services.auth_registry import RegistryError, UserStatus, configured_registry
from services.authorization import require_page_access
from utils.state import SessionState

_STATUS_LABELS = {
    UserStatus.PENDING: "Menunggu",
    UserStatus.APPROVED: "Disetujui",
    UserStatus.REJECTED: "Ditolak",
    UserStatus.REVOKED: "Dicabut",
}


admin = require_page_access("Admin")
registry = configured_registry()
st.title("Persetujuan pengguna")
st.caption("Kelola akses akun berdasarkan wallet dan role yang diajukan.")

try:
    users = registry.list_users()
except RegistryError as error:
    st.error(str(error))
    st.stop()

for user in users:
    with st.container(border=True):
        left, right = st.columns([3, 1])
        with left:
            st.write(f"**{user.display_name}** · {user.role.value}")
            st.code(user.wallet_address)
            st.caption(f"Status: {_STATUS_LABELS.get(user.status, user.status.value)}")
        with right:
            if user.status is UserStatus.PENDING:
                if st.button("Setujui", key=f"approve_{user.wallet_address}", icon=":material/check:", type="primary"):
                    try:
                        registry.approve(user.wallet_address, admin.wallet_address)
                        SessionState.set_flash(f"Akses {user.display_name} disetujui.")
                        st.rerun()
                    except RegistryError as error:
                        st.error(str(error))
                if st.button("Tolak", key=f"reject_{user.wallet_address}", icon=":material/block:"):
                    try:
                        registry.reject(user.wallet_address, admin.wallet_address)
                        SessionState.set_flash(f"Pendaftaran {user.display_name} ditolak.")
                        st.rerun()
                    except RegistryError as error:
                        st.error(str(error))
            elif user.status is UserStatus.APPROVED and user.wallet_address != registry.initial_admin:
                if st.button("Cabut akses", key=f"revoke_{user.wallet_address}", icon=":material/person_off:"):
                    try:
                        registry.revoke(user.wallet_address, admin.wallet_address)
                        SessionState.set_flash(f"Akses {user.display_name} dicabut.")
                        st.rerun()
                    except RegistryError as error:
                        st.error(str(error))
