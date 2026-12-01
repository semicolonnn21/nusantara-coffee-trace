from html import escape

import streamlit as st
from web3 import Web3

from components.forms import render_transfer_form
from config.constants import STATUS_DESCRIPTIONS, UPDATE_STATUS_TRANSITIONS
from ui.components import (
    address_chip,
    empty_state,
    illustration_card,
    network_unavailable,
    note,
    section_header,
    status_badge,
    stepper,
    timeline,
)
from ui.feedback import friendly_error, show_pending_note
from ui.network import network_label
from ui.page_utils import get_service_or_stop, page_header, resolve_token_id, wallet_heading
from ui.transactions import cancel_pending_action, queue_transaction, render_wallet
from utils.helpers import (
    format_number,
    format_timestamp,
    zero_address,
)
from utils.state import SessionState
from services.authorization import require_page_access

require_page_access()
service, network = get_service_or_stop()

page_header(
    "Detail Kopi",
    "Periksa identitas batch, status perjalanan, custody, dan riwayat on-chain.",
)

batch_service_error = None
try:
    available_batches = service.get_all_batches()
except Exception as error:
    available_batches = []
    batch_service_error = error

if batch_service_error:
    network_unavailable(friendly_error(batch_service_error))
    st.stop()

token_id = resolve_token_id(service)

selector_cols = st.columns([1.2, 1, 2.8], vertical_alignment="bottom")
with selector_cols[0]:
    selected_token = st.number_input(
        "Token ID",
        min_value=1,
        value=int(token_id),
        step=1,
        key="detail_token_number",
    )
with selector_cols[1]:
    open_clicked = st.button(
        "Buka batch",
        icon=":material/arrow_forward:",
        width="stretch",
    )

if open_clicked and int(selected_token) != int(token_id):
    SessionState.set_selected_token(int(selected_token))
    st.query_params["token"] = str(int(selected_token))
    st.rerun()

token_id = int(token_id)

try:
    batch = service.get_batch(token_id)
    owner = service.get_batch_owner(token_id)
    pending_receiver = service.get_pending_receiver(token_id)
    history = service.get_history(token_id)
    token_uri = service.get_token_uri(token_id)
except Exception as error:
    if available_batches:
        st.error(friendly_error(error))
        st.caption("Pilih Token ID lain yang tersedia pada daftar batch.")
    else:
        empty_state(
            "Belum ada batch",
            "Buat batch pertama untuk membuka passport digital kopi.",
        )
        if st.button(
            "Tambah batch pertama",
            icon=":material/add_circle:",
            type="primary",
        ):
            st.switch_page("app_pages/tambah_batch.py")
    st.stop()

left, right = st.columns([1.6, 1], gap="large")

with right:
    wallet_heading()
    render_wallet(service, key="wallet_detail")

    with st.container(border=True):
        st.markdown("### Metadata NFT")
        st.caption("URI metadata yang tersimpan pada kontrak.")
        st.code(token_uri or "-", language=None, wrap_lines=True)
        st.divider()
        st.html(
            '<div style="display:grid;gap:.55rem">'
            '<div><span class="coffee-small coffee-muted">Kontrak</span>'
            f'<div class="coffee-mono">{escape(network["contract_address"])}</div></div>'
            '<div><span class="coffee-small coffee-muted">Jaringan</span>'
            f'<div>{network_label(network["chain_id"])} · Chain {network["chain_id"]}</div></div>'
            "</div>"
        )

with left:
    st.html(
        '<div class="coffee-card" style="margin-bottom:.9rem">'
        '<div style="display:flex;align-items:flex-start;justify-content:space-between;'
        'gap:1rem;flex-wrap:wrap">'
        "<div>"
        f'<div class="coffee-batch-id">BATCH #{batch["token_id"]}</div>'
        f'<h2 style="margin:.15rem 0 .25rem;font-family:var(--font-primary);'
        f'font-size:1.85rem;line-height:1.1">{escape(batch["coffee_name"])}</h2>'
        f'<div class="coffee-batch-origin">{escape(batch["origin"])}</div>'
        "</div>"
        f"{status_badge(batch['status'])}"
        "</div>"
        '<div class="coffee-detail-facts">'
        f"<div><span class=\"coffee-small coffee-muted\">Jumlah</span>"
        f"<div style=\"font-weight:600\">{format_number(batch['quantity'])} kg</div></div>"
        f"<div><span class=\"coffee-small coffee-muted\">Dibuat</span>"
        f"<div style=\"font-weight:600\">{escape(format_timestamp(batch['created_at']))}</div></div>"
        f"<div><span class=\"coffee-small coffee-muted\">Pemilik</span>"
        f"<div>{address_chip(owner)}</div></div>"
        "</div></div>"
    )

    _STATUS_ART = {
        0: "empty-batch.svg",
        1: "harvest.svg",
        2: "roast.svg",
        3: "ship.svg",
        4: "retail.svg",
        5: "retail.svg",
        6: "sold.svg",
    }
    illustration_card(_STATUS_ART.get(batch["status"], "empty-batch.svg"))

    with st.container(border=True):
        head_left, head_right = st.columns([1.4, 1])
        with head_left:
            st.markdown("### Perjalanan batch")
        with head_right:
            st.html(
                '<div style="text-align:right">'
                f"{status_badge(batch['status'])}</div>"
            )
        st.caption(STATUS_DESCRIPTIONS.get(batch["status"], ""))
        stepper(batch["status"])

    account = SessionState.get("wallet_account", "")
    is_owner = bool(account) and account.lower() == owner.lower()
    is_receiver = (
        bool(account)
        and not zero_address(pending_receiver)
        and account.lower() == pending_receiver.lower()
    )
    pending = SessionState.get_pending_action()

    with st.container(border=True):
        st.markdown("#### Kepemilikan & aksi")
        if account:
            if is_owner:
                note("Wallet aktif adalah pemilik batch ini.", kind="success")
            else:
                note("Wallet aktif bukan pemilik batch ini.", kind="info")
        else:
            note("Hubungkan MetaMask pada panel kanan untuk melakukan aksi.", kind="info")

        if not zero_address(pending_receiver):
            st.html(
                '<div class="coffee-card" style="margin:.6rem 0;padding:.8rem .9rem">'
                '<span class="coffee-small coffee-muted">Penerima yang dituju</span>'
                f'<div style="margin-top:.2rem">{address_chip(pending_receiver)}</div>'
                "</div>"
            )

        action_cols = st.columns(3)

        with action_cols[0]:
            if st.button(
                "Update status",
                icon=":material/published_with_changes:",
                width="stretch",
                disabled=not is_owner or not UPDATE_STATUS_TRANSITIONS.get(batch["status"]),
            ):
                SessionState.set_selected_token(token_id)
                st.switch_page("app_pages/update_status.py")

        with action_cols[1]:
            shipping_label = "Pengiriman"
            if batch["status"] == 3 and is_receiver:
                shipping_label = "Terima batch"
            if st.button(
                shipping_label,
                icon=":material/local_shipping:",
                width="stretch",
                disabled=not (
                    (batch["status"] == 2 and is_owner)
                    or (batch["status"] == 3 and is_receiver)
                ),
            ):
                SessionState.set_selected_token(token_id)
                st.switch_page("app_pages/shipping.py")

        with action_cols[2]:
            if st.button(
                "Riwayat transaksi",
                icon=":material/receipt_long:",
                width="stretch",
            ):
                SessionState.set_selected_token(token_id)
                st.switch_page("app_pages/transaksi.py")

        if batch["status"] in (2, 3):
            note(
                "Pengalihan kepemilikan generik tidak tersedia untuk status "
                "PROCESSED atau IN_TRANSIT. Gunakan alur pengiriman dua pihak.",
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
        elif is_owner:
            transfer_data = render_transfer_form(
                token_id=token_id,
                current_owner=owner,
                current_status=batch["status"],
                key="detail_transfer_form",
            )
            if transfer_data:
                contract_function = service.build_transfer_custody(
                    token_id=token_id,
                    new_owner=transfer_data["new_owner"],
                )
                queue_transaction(
                    action="transfer_custody",
                    contract_function=contract_function,
                    contract_address=service.contract_address,
                    action_label="Alihkan kepemilikan",
                    success_message=(
                        f"Custody batch #{token_id} berhasil dialihkan ke "
                        f"{Web3.to_checksum_address(transfer_data['new_owner'])}."
                    ),
                    expected_account=owner,
                    expected_label="Pemilik batch",
                    token_id=token_id,
                )
        else:
            note(
                "Hanya pemilik batch yang dapat mengalihkan custody.",
                kind="warning",
            )

section_header(
    f"Riwayat on-chain ({len(history)} catatan)",
    description="Perubahan status dan custody yang tercatat pada kontrak.",
)
timeline(history)
