from html import escape

import streamlit as st

from services.batch_service import get_batch_service
from ui.components import network_unavailable
from ui.feedback import friendly_error
from utils.helpers import safe_int
from utils.state import SessionState


def page_header(title: str, subtitle: str) -> None:
    st.html(
        '<div class="coffee-page-head">'
        f"<h1>{escape(title)}</h1>"
        f"<p>{escape(subtitle)}</p>"
        "</div>"
    )


def get_service_or_stop():
    try:
        service = get_batch_service()
        network = service.get_network_info()
        return service, network
    except Exception as error:
        network_unavailable(friendly_error(error))
        st.stop()


def resolve_token_id(service, default: int | None = None) -> int:
    query_value = st.query_params.get("token")
    if query_value:
        token_id = safe_int(query_value, 0)
        if token_id > 0:
            SessionState.set_selected_token(token_id)
            return token_id

    selected = SessionState.get_selected_token()
    if selected:
        return int(selected)

    if default is not None:
        return int(default)

    batches = service.get_all_batches()
    if batches:
        return int(batches[-1]["token_id"])

    return int(SessionState.get("last_token_id", 1) or 1)


def open_token(token_id: int) -> None:
    SessionState.set_selected_token(token_id)
    st.query_params["token"] = str(token_id)
    st.switch_page("app_pages/detail_kopi.py")


def wallet_heading(text: str = "Wallet & konfirmasi") -> None:
    st.html(f'<div class="coffee-wallet-label">{escape(text)}</div>')
