import streamlit as st

from components.forms import render_receive_form, render_ship_form
from ui.components import (
    address_chip,
    empty_state,
    illustration_card,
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
from utils.helpers import zero_address
from utils.state import SessionState
from services.authorization import require_page_access

require_page_access()
service, network = get_service_or_stop()

page_header(
    "Pengiriman Batch",
    "Pengirim memulai pengiriman, lalu penerima mengonfirmasi penerimaan. "
    "Custody berpindah setelah kedua pihak menyelesaikan langkahnya.",
)

try:
    available_batches = service.get_all_batches()
except Exception as error:
    network_unavailable(friendly_error(error))
    st.stop()

if not available_batches:
    empty_state(
        "Belum ada batch untuk dikirim",
        "Batch harus diproses terlebih dahulu sebelum masuk ke alur pengiriman.",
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
        key="shipping_token_number",
    )
with selector_cols[1]:
    if st.button("Buka batch", width="stretch"):
        SessionState.set_selected_token(int(selected_token))
        st.query_params["token"] = str(int(selected_token))
        st.rerun()

try:
    batch = service.get_batch(token_id)
    owner = service.get_batch_owner(token_id)
    pending_receiver = service.get_pending_receiver(token_id)
except Exception as error:
    st.error(friendly_error(error))
    st.stop()

left, right = st.columns([1.6, 1], gap="large")

with right:
    wallet_heading()
    render_wallet(service, key="wallet_shipping")
    illustration_card("ship")

    with st.container(border=True):
        st.markdown("### Status batch")
        st.html(f'<div style="margin:.2rem 0 .6rem">{status_badge(batch["status"])}</div>')
        st.caption(f"Batch #{token_id} · {batch['coffee_name']}")
        stepper(batch["status"])
        st.divider()
        st.html(
            '<div style="display:grid;gap:.55rem">'
            '<div><span class="coffee-small coffee-muted">Pemilik / pengirim</span>'
            f'<div style="margin-top:.18rem">{address_chip(owner)}</div></div>'
            '<div><span class="coffee-small coffee-muted">Penerima dituju</span>'
            f'<div style="margin-top:.18rem">'
            f'{address_chip(pending_receiver) if not zero_address(pending_receiver) else "<span class=\'coffee-muted\'>Belum ditentukan</span>"}'
            "</div></div></div>"
        )
        if st.button(
            "Lihat detail batch",
            icon=":material/coffee:",
            width="stretch",
        ):
            open_token(token_id)

with left:
    account = SessionState.get("wallet_account", "")
    is_owner = bool(account) and account.lower() == owner.lower()
    is_receiver = (
        bool(account)
        and not zero_address(pending_receiver)
        and account.lower() == pending_receiver.lower()
    )
    pending = SessionState.get_pending_action()

    if pending:
        show_pending_note(pending.get("action_label", "Transaksi"))
        if st.button(
            "Batalkan transaksi tertunda",
            icon=":material/close:",
            width="stretch",
        ):
            cancel_pending_action()

    ship_tab, receive_tab = st.tabs(["Kirim batch", "Terima batch"])

    with ship_tab:
        if batch["status"] == 2:
            if not account:
                note(
                    "Hubungkan MetaMask dan gunakan akun pemilik batch "
                    "untuk memulai pengiriman.",
                    kind="info",
                )
            elif not is_owner:
                note(
                    "Wallet aktif bukan pemilik batch. Hanya pemilik yang "
                    "dapat memulai pengiriman.",
                    kind="warning",
                )
            elif not pending:
                ship_data = render_ship_form(
                    token_id=token_id,
                    current_owner=owner,
                    pending_receiver=pending_receiver,
                    key=f"ship_form_{token_id}",
                )
                if ship_data:
                    contract_function = service.build_ship(
                        token_id=token_id,
                        receiver=ship_data["receiver"],
                    )
                    queue_transaction(
                        action="ship",
                        contract_function=contract_function,
                        contract_address=service.contract_address,
                        action_label="Mulai Pengiriman",
                        success_message=(
                            f"Batch #{token_id} berhasil dikirim. "
                            "Penerima kini dapat mengonfirmasi penerimaan."
                        ),
                        expected_account=owner,
                        expected_label="Pemilik / pengirim",
                        token_id=token_id,
                    )
        elif batch["status"] == 3:
            note(
                "Batch sudah dalam pengiriman. Konfirmasi penerimaan "
                "dilakukan oleh penerima pada tab Terima batch.",
                kind="info",
            )
            st.html(
                '<div class="coffee-card" style="padding:.8rem .9rem;margin-top:.5rem">'
                '<span class="coffee-small coffee-muted">Dikirim kepada</span>'
                f'<div style="margin-top:.2rem">{address_chip(pending_receiver)}</div>'
                "</div>"
            )
        elif batch["status"] < 2:
            note(
                "Batch harus berstatus PROCESSED sebelum dapat dikirim. "
                "Selesaikan proses panen dan pengolahan terlebih dahulu.",
                kind="warning",
            )
        else:
            note(
                "Batch sudah melewati tahap pengiriman.",
                kind="success",
            )

    with receive_tab:
        if batch["status"] == 3:
            if zero_address(pending_receiver):
                note("Penerima belum ditentukan oleh pengirim.", kind="warning")
            elif not account:
                note(
                    "Hubungkan MetaMask dengan wallet penerima yang dituju.",
                    kind="info",
                )
            elif not is_receiver:
                note(
                    "Wallet aktif bukan penerima yang dituju. Konfirmasi "
                    "hanya dapat dilakukan oleh wallet penerima.",
                    kind="warning",
                )
            elif not pending:
                receive_data = render_receive_form(
                    token_id=token_id,
                    current_owner=owner,
                    expected_receiver=pending_receiver,
                    key=f"receive_form_{token_id}",
                )
                if receive_data:
                    contract_function = service.build_receive(token_id=token_id)
                    queue_transaction(
                        action="receive",
                        contract_function=contract_function,
                        contract_address=service.contract_address,
                        action_label="Terima Batch",
                        success_message=(
                            f"Batch #{token_id} diterima. Status berubah "
                            "menjadi WAREHOUSED dan custody berpindah ke penerima."
                        ),
                        expected_account=pending_receiver,
                        expected_label="Penerima yang dituju",
                        token_id=token_id,
                    )
        elif batch["status"] == 4:
            note(
                "Penerimaan batch ini sudah dikonfirmasi.",
                kind="success",
            )
        elif batch["status"] > 4:
            note(
                "Batch sudah melewati tahap warehouse.",
                kind="success",
            )
        else:
            note(
                "Belum ada pengiriman aktif untuk dikonfirmasi.",
                kind="info",
            )
