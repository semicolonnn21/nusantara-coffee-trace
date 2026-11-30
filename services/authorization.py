from __future__ import annotations

import streamlit as st

from services.auth_registry import UserRecord, UserRole, UserStatus, configured_registry
from utils.state import SessionState


class AuthorizationError(PermissionError):
    pass


_ROLE_ACTIONS = {
    UserRole.FARMER: {"view_traceability", "create_batch", "update_harvest"},
    UserRole.PROCESSOR: {"view_traceability", "update_processing"},
    UserRole.WAREHOUSE: {"view_traceability", "receive_shipment", "update_warehouse"},
    UserRole.RETAILER: {"view_traceability", "update_retail", "mark_sold"},
    UserRole.ADMIN: {"view_traceability", "approve_users", "reject_users", "revoke_users"},
}


def current_user() -> UserRecord | None:
    user = SessionState.get_auth_user()
    if user is not None:
        return user

    if not SessionState.get("auth_verified", False):
        return None
    wallet = SessionState.get("auth_wallet", "")
    if not wallet:
        return None
    try:
        user = configured_registry().get_user(wallet)
    except Exception:
        return None
    if user is not None:
        SessionState.set_auth_user(user)
    return user


def restore_authenticated_user() -> UserRecord | None:
    """Rehydrate the approved session user before multipage navigation runs."""
    return current_user()


def require_authenticated_user() -> UserRecord:
    user = current_user()
    if user is None:
        raise AuthorizationError("Silakan login dengan MetaMask terlebih dahulu.")
    return user


def require_approved_user() -> UserRecord:
    user = require_authenticated_user()
    if user.status is not UserStatus.APPROVED:
        raise AuthorizationError("Akun belum disetujui untuk mengakses aplikasi.")
    return user


def require_role(*roles: UserRole | str) -> UserRecord:
    user = require_approved_user()
    allowed = {role if isinstance(role, UserRole) else UserRole(role) for role in roles}
    if user.role not in allowed:
        raise AuthorizationError("Role akun ini tidak memiliki akses ke halaman tersebut.")
    return user


def can_perform(user: UserRecord | None, action: str) -> bool:
    if user is None:
        raise AuthorizationError("Pengguna belum login.")
    if user.status is not UserStatus.APPROVED:
        return False
    return action in _ROLE_ACTIONS.get(user.role, set())


def require_page_access(*roles: UserRole | str) -> UserRecord | None:
    try:
        return require_role(*roles) if roles else require_approved_user()
    except AuthorizationError as error:
        st.warning(str(error))
        st.page_link("app_pages/login.py", label="Login dengan MetaMask", icon=":material/login:")
        st.stop()
