import streamlit as st

from components.auth_wallet import render_auth_wallet
from services.auth_registry import RegistryError, UserRole, configured_registry
from services.auth_service import AuthError, AuthService
from services.session_auth import SessionTokenError, configured_session_secret, issue_session_token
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

    # Both values are one-shot trigger values. The account trigger is consumed
    # when the challenge is created, so keep it until the signature rerun;
    # otherwise that rerun has no wallet to verify the signature against.
    if SessionState.get("auth_flow_purpose") != purpose:
        SessionState.set("auth_flow_purpose", purpose)
        SessionState.set("auth_flow_account", "")
    account = str(getattr(result, "account", "") or "").lower()
    if account:
        SessionState.set("auth_flow_account", account)
    else:
        account = str(SessionState.get("auth_flow_account", "") or "").lower()
    signature = str(getattr(result, "signature", "") or "")

    if account and not pending:
        SessionState.set("auth_challenge", service.create_challenge(account, purpose))
        st.rerun()

    if signature and pending and account:
        SessionState.set("auth_challenge", None)
        SessionState.set("auth_flow_account", "")
        try:
            if purpose == "login":
                user = service.login(account, signature)
            else:
                user = service.register(account, signature, display_name, role)
            if purpose == "login":
                token = issue_session_token(user.wallet_address, configured_session_secret())
                SessionState.set("auth_session_token", token)
                SessionState.set_auth_user(user)
                st.rerun()
            SessionState.set("auth_notice", user)
            st.rerun()
        except (AuthError, SessionTokenError) as error:
            st.error(str(error))
    return result


def role_options():
    return [UserRole.FARMER, UserRole.PROCESSOR, UserRole.WAREHOUSE, UserRole.RETAILER]
