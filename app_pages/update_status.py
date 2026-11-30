import streamlit as st

from components.forms import render_update_status_form
from config.constants import (
    STATUS_DESCRIPTIONS,
    STATUS_LABELS,
    UPDATE_STATUS_TRANSITIONS,
)
from ui.components import (
    empty_state,
    network_unavailable,
    note,
    status_badge,
    stepper,
)
from ui.feedback import friendly_error, show_pending_note
from ui.page_utils import (
    get_service_or_stop,
    open_token,
    page_header,
    resolve_token_id,
    wallet_heading,
)
from ui.transactions import cancel_pending_action, queue_transaction, render_wallet
from utils.state import SessionState
from services.authorization import require_page_access

require_page_access()
service, network = get_service_or_stop()

page_header(
    "Update Status Batch",
    "Ubah status batch sesuai urutan rantai pasok. Hanya pemilik NFT yang dapat mengirim transaksi.",
)

try:
    available_batches = service.get_all_batches()
except Exception as error:
    network_unavailable(friendly_error(error))
    st.stop()

if not available_batches:
    empty_state(
        "Belum ada batch",
        "Buat batch terlebih dahulu sebelum memperbarui status.",
    )
    if st.button(
        "Tambah batch",
        icon=":material/add_circle:",
        type="primary",
        width="stretch",
    ):
        st.switch_page("app_pages/tambah_batch.py")
    st.stop()

token_id = resolve_token_id(service)

selector_cols = st.columns([1.2, 1, 2.8], vertical_alignment="bottom")
with selector_cols[0]:
    selected_token = st.number_input(
        "Token ID",
        min_value=1,
        value=int(token_id),
        step=1,
        key="update_token_number",
    )
with selector_cols[1]:
    if st.button("Buka batch", width="stretch"):
        SessionState.set_selected_token(int(selected_token))
        st.query_params["token"] = str(int(selected_token))
        st.rerun()

try:
    batch = service.get_batch(token_id)
    owner = service.get_batch_owner(token_id)
    history = service.get_history(token_id)
except Exception as error:
    st.error(friendly_error(error))
    st.stop()

allowed_transitions = UPDATE_STATUS_TRANSITIONS.get(batch["status"], [])

left, right = st.columns([1.5, 1], gap="large")

with right:
    wallet_heading()
    render_wallet(service, key="wallet_update_status")

    with st.container(border=True):
        st.markdown("### Status saat ini")
        st.html(f'<div style="margin:.2rem 0 .6rem">{status_badge(batch["status"])}</div>')
        st.caption(STATUS_DESCRIPTIONS.get(batch["status"], ""))
        stepper(batch["status"])
        st.divider()
        st.caption(
            "Pemilik batch:"
        )
        st.code(owner, language=None, wrap_lines=True)
        if st.button(
            "Lihat detail batch",
            icon=":material/coffee:",
            width="stretch",
        ):
            open_token(token_id)

with left:
    account = SessionState.get("wallet_account", "")
    is_owner = bool(account) and account.lower() == owner.lower()
    pending = SessionState.get_pending_action()

    if batch["status"] == 2:
        note(
            "Batch berstatus PROCESSED. Langkah berikutnya adalah memulai "
            "pengiriman melalui halaman Pengiriman.",
            kind="info",
        )
        if st.button(
            "Buka alur pengiriman",
            icon=":material/local_shipping:",
            type="primary",
            width="stretch",
        ):
            SessionState.set_selected_token(token_id)
            st.query_params["token"] = str(token_id)
            st.switch_page("app_pages/shipping.py")
    elif batch["status"] == 3:
        note(
            "Batch sedang IN_TRANSIT. Status hanya dapat diubah oleh "
            "penerima melalui konfirmasi penerimaan.",
            kind="info",
        )
        if st.button(
            "Buka konfirmasi penerimaan",
            icon=":material/inventory_2:",
            type="primary",
            width="stretch",
        ):
            SessionState.set_selected_token(token_id)
            st.query_params["token"] = str(token_id)
            st.switch_page("app_pages/shipping.py")
    elif not allowed_transitions:
        note(
            "Batch sudah berada pada status akhir. Tidak ada transisi "
            "status yang tersedia.",
            kind="success",
        )
    elif not account:
        note(
            "Hubungkan MetaMask pada panel kanan untuk memperbarui status.",
            kind="info",
        )
    elif not is_owner:
        note(
            "Wallet aktif bukan pemilik batch ini. Hanya pemilik NFT yang "
            "dapat mengubah status.",
            kind="warning",
        )
    elif pending:
        show_pending_note(pending.get("action_label", "Transaksi"))
        if st.button(
            "Batalkan transaksi tertunda",
            icon=":material/close:",
            width="stretch",
        ):
            cancel_pending_action()
    else:
        next_status = render_update_status_form(
            token_id=token_id,
            current_status=batch["status"],
            allowed_transitions=allowed_transitions,
            key=f"update_status_form_{token_id}",
        )

        if next_status is not None:
            contract_function = service.build_update_status(
                token_id=token_id,
                new_status=next_status,
            )
            queue_transaction(
                action="update_status",
                contract_function=contract_function,
                contract_address=service.contract_address,
                action_label=f"Ubah ke {STATUS_LABELS[next_status]}",
                success_message=(
                    f"Status batch #{token_id} berhasil diubah menjadi "
                    f"{STATUS_LABELS[next_status]}."
                ),
                expected_account=owner,
                expected_label="Pemilik batch",
                token_id=token_id,
            )

    st.divider()
    st.caption(
        f"Batch memiliki {len(history)} catatan riwayat on-chain."
    )
