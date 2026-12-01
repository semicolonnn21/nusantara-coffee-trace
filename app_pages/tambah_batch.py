import streamlit as st

from components.forms import render_create_batch_form
from ui.components import illustration_card, note
from ui.feedback import show_pending_note
from ui.network import network_label
from ui.page_utils import get_service_or_stop, page_header, wallet_heading
from ui.transactions import cancel_pending_action, queue_transaction, render_wallet
from utils.helpers import format_number
from utils.state import SessionState
from services.authorization import require_page_access

require_page_access("Farmer")
service, network = get_service_or_stop()

page_header(
    "Tambah Batch Kopi",
    "Catat batch kopi sebagai NFT dan simpan identitasnya di blockchain.",
)

left, right = st.columns([1.55, 1], gap="large")

with right:
    wallet_heading()
    render_wallet(service, key="wallet_create_batch")

    with st.container(border=True):
        st.html(
            '<div class="coffee-info-panel">'
            '<div style="margin-top:0.4rem;">'
             '<h3 style="margin:0 0 .5rem 0;color:var(--color-text-primary);font-size:1rem;font-weight:600;">'
             'Yang terjadi setelah batch dibuat</h3>'
            '<p style="margin:0 0 .5rem 0;color:var(--color-text-primary);font-size:0.85rem;line-height:1.6;">'
            '1. Batch mendapat <strong>Token ID</strong> baru.<br>'
            '2. Wallet Anda menjadi <strong>pemilik pertama</strong> NFT.<br>'
            '3. Status awal batch adalah <strong>Dibuat</strong>.<br>'
            '4. Riwayat <code>BATCH_CREATED</code> tersimpan on-chain.</p>'
            '<hr style="border:none;border-top:1px solid var(--color-sand);margin:.6rem 0;">'
            f'<p style="margin:0;font-size:0.75rem;color:var(--color-text-secondary);">'
            f'Biaya gas dikonfirmasi di MetaMask pada {network_label(network["chain_id"])} '
            f'(Chain {format_number(network["chain_id"])}).</p>'
            '</div>'
            '</div>',
        )

    illustration_card("harvest.svg")

with left:
    pending = SessionState.get_pending_action()
    if pending:
        show_pending_note(pending.get("action_label", "Transaksi"))
        if st.button(
            "Batalkan transaksi tertunda",
            icon=":material/close:",
            width="stretch",
        ):
            cancel_pending_action()
        st.stop()

    batch_data = render_create_batch_form(key="create_batch")

    if batch_data:
        account = SessionState.get("wallet_account", "")
        contract_function = service.build_create_batch(
            coffee_name=batch_data["coffee_name"],
            origin=batch_data["origin"],
            quantity=batch_data["quantity"],
            metadata_uri=batch_data["metadata_uri"],
        )
        queue_transaction(
            action="create_batch",
            contract_function=contract_function,
            contract_address=service.contract_address,
            action_label="Buat batch",
            success_message=(
                f"Batch {batch_data['coffee_name']} berhasil dibuat dan "
                "tersimpan sebagai NFT."
            ),
            expected_account=account,
            expected_label="Akun pembuat",
            token_id=None,
        )
    else:
        note(
            "Hubungkan wallet MetaMask sebelum mengonfirmasi transaksi. "
            f"Pilih {network_label(network['chain_id'])} di MetaMask.",
            kind="info",
        )
