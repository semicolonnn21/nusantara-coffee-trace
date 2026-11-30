import streamlit as st

from config.constants import APP_NAME, APP_TAGLINE, APP_VERSION, ASSETS_DIR
from config.settings import configure_page
from services.batch_service import get_batch_service
from services.blockchain import BlockchainError
from services.authorization import restore_authenticated_user
from services.authorization import restore_session_token
from components.auth_wallet import render_session_bridge
from ui.components import (
    load_styles,
    network_card,
    network_unavailable,
    page_footer,
    wallet_sidebar,
)
from ui.feedback import friendly_error, render_flash
from utils.state import SessionState, init_state

configure_page()
load_styles()
init_state()
browser_session = render_session_bridge(
    key="auth_session_bridge",
    command=(
        f"set:{SessionState.get('auth_session_token')}"
        if SessionState.get("auth_session_token")
        else ""
    ),
)
browser_token = str(getattr(browser_session, "session_token", "") or "")
if browser_token:
    restore_session_token(browser_token)
else:
    restore_authenticated_user()

st.logo(
    str(ASSETS_DIR / "logo.svg"),
    size="large",
    icon_image=str(ASSETS_DIR / "logo-mark.svg"),
)
st.sidebar.caption(APP_TAGLINE)

pages = {
    "Publik": [
        st.Page(
            "app_pages/landing.py",
            title="Landing",
            icon=":material/home:",
            url_path="",
            default=True,
        ),
        st.Page(
            "app_pages/login.py",
            title="Login",
            icon=":material/login:",
            url_path="login",
        ),
        st.Page(
            "app_pages/register.py",
            title="Register",
            icon=":material/person_add:",
            url_path="register",
        ),
    ],
    "Ringkasan (Protected)": [
        st.Page(
            "app_pages/dashboard.py",
            title="Dashboard",
            icon=":material/dashboard:",
            url_path="dashboard",
        ),
    ],
    "Operasional": [
        st.Page(
            "app_pages/daftar_batch.py",
            title="Daftar Batch",
            icon=":material/inventory_2:",
            url_path="batch",
        ),
        st.Page(
            "app_pages/tambah_batch.py",
            title="Tambah Batch",
            icon=":material/add_circle:",
            url_path="tambah",
        ),
        st.Page(
            "app_pages/update_status.py",
            title="Update Status",
            icon=":material/published_with_changes:",
            url_path="status",
        ),
        st.Page(
            "app_pages/shipping.py",
            title="Pengiriman",
            icon=":material/local_shipping:",
            url_path="pengiriman",
        ),
    ],
    "Penelusuran (Protected)": [
        st.Page(
            "app_pages/detail_kopi.py",
            title="Detail Kopi",
            icon=":material/coffee:",
            url_path="kopi",
        ),
        st.Page(
            "app_pages/transaksi.py",
            title="Transaksi",
            icon=":material/receipt_long:",
            url_path="transaksi",
        ),
    ],
    "Administrasi": [
        st.Page(
            "app_pages/admin_users.py",
            title="Users",
            icon=":material/manage_accounts:",
            url_path="admin_users",
        ),
    ],
}

navigation = st.navigation(pages, position="sidebar", expanded=True)

render_flash()

try:
    navigation.run()
except BlockchainError as error:
    network_unavailable(friendly_error(error))

st.sidebar.divider()

network_info = None
try:
    batch_service = get_batch_service()
    network_info = batch_service.get_network_info()
except Exception:
    network_info = None

with st.sidebar:
    network_card(
        connected=network_info is not None,
        chain_id=network_info.get("chain_id") if network_info else None,
        block_number=network_info.get("block_number") if network_info else None,
        contract_address=network_info.get("contract_address", "") if network_info else "",
    )
    wallet_sidebar(
        SessionState.get("wallet_account", ""),
        SessionState.get("wallet_chain_id", ""),
    )
st.sidebar.caption(f"{APP_NAME} · v{APP_VERSION}")

page_footer()
