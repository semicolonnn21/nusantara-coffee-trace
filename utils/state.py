import streamlit as st

_DEFAULTS = {
    "selected_token_id": None,
    "last_token_id": 1,
    "wallet_connected": False,
    "wallet_account": "",
    "wallet_chain_id": "",
    "processed_metamask_txs": None,
    "pending_action": None,
    "flash": None,
    "auth_user": None,
    "auth_wallet": "",
    "auth_verified": False,
    "auth_restore_error": "",
    "auth_session_token": "",
    "auth_challenge": None,
    "auth_flow_account": "",
    "auth_flow_purpose": "",
    "auth_notice": None,
}


class SessionState:
    @classmethod
    def initialize(cls) -> None:
        for key, default in _DEFAULTS.items():
            if key not in st.session_state:
                st.session_state[key] = set() if key == "processed_metamask_txs" else default

    @classmethod
    def get(cls, key: str, default=None):
        return st.session_state.get(key, default)

    @classmethod
    def set(cls, key: str, value) -> None:
        st.session_state[key] = value

    @classmethod
    def update(cls, **kwargs) -> None:
        for key, value in kwargs.items():
            st.session_state[key] = value

    @classmethod
    def clear(cls) -> None:
        for key in _DEFAULTS:
            st.session_state.pop(key, None)

    @classmethod
    def set_flash(cls, message: str, kind: str = "success") -> None:
        st.session_state["flash"] = {"message": message, "kind": kind}

    @classmethod
    def pop_flash(cls):
        flash = st.session_state.get("flash")
        st.session_state["flash"] = None
        return flash

    @classmethod
    def set_selected_token(cls, token_id: int) -> None:
        st.session_state["selected_token_id"] = int(token_id)
        st.session_state["last_token_id"] = int(token_id)

    @classmethod
    def get_selected_token(cls) -> int | None:
        value = st.session_state.get("selected_token_id")
        return int(value) if value is not None else None

    @classmethod
    def set_wallet_info(cls, account: str, chain_id: str) -> None:
        st.session_state["wallet_connected"] = bool(account)
        st.session_state["wallet_account"] = account or ""
        st.session_state["wallet_chain_id"] = chain_id or ""

    @classmethod
    def clear_wallet_info(cls) -> None:
        st.session_state["wallet_connected"] = False
        st.session_state["wallet_account"] = ""
        st.session_state["wallet_chain_id"] = ""

    @classmethod
    def set_auth_user(cls, user) -> None:
        st.session_state["auth_user"] = user
        st.session_state["auth_wallet"] = user.wallet_address if user else ""
        st.session_state["auth_verified"] = bool(user)

    @classmethod
    def get_auth_user(cls):
        return st.session_state.get("auth_user")

    @classmethod
    def clear_auth(cls) -> None:
        st.session_state["auth_user"] = None
        st.session_state["auth_wallet"] = ""
        st.session_state["auth_verified"] = False
        st.session_state["auth_restore_error"] = ""
        st.session_state["auth_session_token"] = ""
        st.session_state["auth_challenge"] = None
        st.session_state["auth_flow_account"] = ""
        st.session_state["auth_flow_purpose"] = ""

    @classmethod
    def mark_tx_processed(cls, request_id: str, tx_hash: str) -> None:
        processed = st.session_state.get("processed_metamask_txs")
        if not isinstance(processed, set):
            processed = set()
            st.session_state["processed_metamask_txs"] = processed
        processed.add(f"{request_id}:{tx_hash}")

    @classmethod
    def is_tx_processed(cls, request_id: str, tx_hash: str) -> bool:
        processed = st.session_state.get("processed_metamask_txs", set())
        if not isinstance(processed, set):
            return False
        return f"{request_id}:{tx_hash}" in processed

    @classmethod
    def set_pending_action(cls, action: dict) -> None:
        st.session_state["pending_action"] = action

    @classmethod
    def get_pending_action(cls) -> dict | None:
        action = st.session_state.get("pending_action")
        return action if isinstance(action, dict) else None

    @classmethod
    def clear_pending_action(cls) -> None:
        st.session_state["pending_action"] = None


def init_state() -> None:
    SessionState.initialize()
