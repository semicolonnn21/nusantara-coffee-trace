import streamlit as st

from components.auth_wallet import render_auth_wallet
from services.auth_registry import RegistryError, UserRole, configured_registry
from services.auth_service import AuthError, AuthService
from utils.state import SessionState


def get_auth_service() -> AuthService | None:
    try:
        return AuthService(configured_registry())
    except RegistryError as error:
        st.error(str(error))
        return None


def render_auth_flow(*, purpose: str, key: str, display_name: str = "", role=None):
    service = get_auth_service()
    if service is None:
        return None
    pending = SessionState.get("auth_challenge")
    if pending and pending.purpose == purpose:
        service.restore_challenge(pending)
    message = pending.message if pending and pending.purpose == purpose else ""
    result = render_auth_wallet(key=key, message=message)
    account = str(getattr(result, "account", "") or "").lower()
    signature = str(getattr(result, "signature", "") or "")
    if account and not pending:
        SessionState.set("auth_challenge", service.create_challenge(account, purpose))
        st.rerun()
    if signature and pending and account:
        try:
            if purpose == "login":
                user = service.login(account, signature)
            else:
                user = service.register(account, signature, display_name, role)
            SessionState.set("auth_challenge", None)
            if purpose == "login":
                SessionState.set_auth_user(user)
                st.switch_page("app_pages/dashboard.py")
            SessionState.set("auth_notice", user)
            st.rerun()
        except AuthError as error:
            SessionState.set("auth_challenge", None)
            st.error(str(error))
    return result


def role_options():
    return [UserRole.FARMER, UserRole.PROCESSOR, UserRole.WAREHOUSE, UserRole.RETAILER]
