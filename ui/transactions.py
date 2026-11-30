import streamlit as st

from components.wallet import render_wallet_panel
from services.wallet_service import get_wallet_service
from ui.feedback import (
    get_created_token_id,
    process_pending_transaction,
)
from utils.state import SessionState


def queue_transaction(
    *,
    action: str,
    contract_function,
    contract_address: str,
    action_label: str,
    success_message: str,
    expected_account: str = "",
    expected_label: str = "Pihak yang berhak",
    token_id: int | None = None,
) -> None:
    if SessionState.get_pending_action():
        SessionState.set_flash(
            "Masih ada transaksi yang menunggu konfirmasi. "
            "Selesaikan atau batalkan transaksi tersebut terlebih dahulu.",
            "warning",
        )
        st.rerun()

    wallet_service = get_wallet_service()
    pending = wallet_service.build_pending_action(
        action=action,
        contract_function=contract_function,
        contract_address=contract_address,
        action_label=action_label,
        success_message=success_message,
        expected_account=expected_account,
        expected_label=expected_label,
        token_id=token_id,
    )
    SessionState.set_pending_action(pending)
    st.rerun()


def render_wallet(batch_service, *, key: str) -> None:
    pending = SessionState.get_pending_action()
    result = render_wallet_panel(
        key=key,
        chain_id=int(batch_service.w3.eth.chain_id),
        contract_address=batch_service.contract_address,
        tx_data=pending.get("tx_data", "") if pending else "",
        request_id=pending.get("request_id", "") if pending else "",
        expected_account=pending.get("expected_account", "") if pending else "",
        expected_label=pending.get("expected_label", "Pihak yang berhak") if pending else "Pihak yang berhak",
        action_label=pending.get("action_label", "Konfirmasi via MetaMask") if pending else "Konfirmasi via MetaMask",
    )

    if pending:
        finalize_transaction(batch_service.w3, result, batch_service)


def finalize_transaction(w3, result, batch_service) -> None:
    outcome = process_pending_transaction(w3, result)
    if not outcome:
        return

    if outcome.get("ok"):
        pending = outcome.get("pending", {})
        if pending.get("action") == "create_batch":
            token_id = get_created_token_id(
                batch_service,
                outcome.get("receipt"),
            )
            if token_id is None:
                batches = batch_service.get_all_batches()
                token_id = max(
                    (batch["token_id"] for batch in batches),
                    default=None,
                )
            if token_id is not None:
                SessionState.set_selected_token(token_id)
            st.switch_page("app_pages/detail_kopi.py")

    st.rerun()


def cancel_pending_action() -> None:
    SessionState.clear_pending_action()
    SessionState.set_flash("Transaksi tertunda dibatalkan.", "info")
    st.rerun()
