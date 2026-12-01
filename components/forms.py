import streamlit as st
from web3 import Web3

from config.constants import STATUS_LABELS
from ui.components import status_badge


def render_create_batch_form(key: str = "create_batch") -> dict | None:
    with st.form(key, border=True):
        st.subheader("Informasi batch")
        st.caption(
            "Data ini akan disimpan permanen di blockchain dan menjadi "
            "identitas NFT batch kopi."
        )

        col1, col2 = st.columns(2)
        with col1:
            coffee_name = st.text_input(
                "Nama kopi",
                placeholder="Contoh: Arabika Gayo",
                icon=":material/coffee:",
                key=f"{key}_name",
            )
            origin = st.text_input(
                "Asal kopi",
                placeholder="Contoh: Takengon, Aceh",
                icon=":material/map:",
                key=f"{key}_origin",
            )

        with col2:
            quantity = st.number_input(
                "Jumlah (kg)",
                min_value=1,
                max_value=10_000_000,
                value=100,
                step=1,
                key=f"{key}_quantity",
            )
            metadata_uri = st.text_input(
                "Metadata URI",
                value="ipfs://",
                placeholder="ipfs://Qm... atau https://...",
                icon=":material/link:",
                help="URI metadata NFT yang sudah diunggah, misalnya ipfs:// atau https://.",
                key=f"{key}_uri",
            )

        submitted = st.form_submit_button(
            "Buat batch",
            type="primary",
            width="stretch",
            icon=":material/add_circle:",
        )

    if not submitted:
        return None

    values = {
        "coffee_name": coffee_name.strip(),
        "origin": origin.strip(),
        "quantity": int(quantity),
        "metadata_uri": metadata_uri.strip(),
    }

    missing = [
        label
        for field, label in [
            ("coffee_name", "Nama kopi"),
            ("origin", "Asal kopi"),
            ("metadata_uri", "Metadata URI"),
        ]
        if not values[field]
    ]
    if missing:
        st.error(f"Lengkapi field berikut: {', '.join(missing)}.")
        return None

    if len(values["coffee_name"]) > 120:
        st.error("Nama kopi maksimal 120 karakter.")
        return None
    if len(values["origin"]) > 120:
        st.error("Asal kopi maksimal 120 karakter.")
        return None
    if len(values["metadata_uri"]) > 500:
        st.error("Metadata URI maksimal 500 karakter.")
        return None

    return values


def render_update_status_form(
    token_id: int,
    current_status: int,
    allowed_transitions: list[int],
    key: str = "update_status",
) -> int | None:
    if not allowed_transitions:
        return None

    with st.form(key, border=True):
        st.subheader(f"Status batch #{token_id}")
        st.html(
            '<div style="margin:.2rem 0 .8rem">'
            f"<span class=\"coffee-small coffee-muted\" style=\"margin-right:.4rem\">Status saat ini</span>"
            f"{status_badge(current_status)}"
            "</div>"
        )

        new_status = st.selectbox(
            "Status baru",
            options=allowed_transitions,
            format_func=lambda code: STATUS_LABELS.get(code, str(code)),
            key=f"{key}_select",
        )

        submitted = st.form_submit_button(
            "Perbarui status",
            type="primary",
            width="stretch",
            icon=":material/published_with_changes:",
        )

    if submitted and new_status is not None:
        return int(new_status)
    return None


def render_transfer_form(
    token_id: int,
    current_owner: str,
    current_status: int,
    key: str = "transfer_custody",
) -> dict | None:
    with st.form(key, border=True):
        st.subheader("Alihkan kepemilikan")
        st.caption(
            "Alihkan kepemilikan NFT ke wallet lain. Batch berstatus "
            "PROCESSED atau IN_TRANSIT harus melalui alur pengiriman."
        )
        st.html(
            '<div style="margin:.15rem 0 .7rem">'
            f'<span class="coffee-small coffee-muted">Pemilik sekarang</span><br>'
            f'<code>{Web3.to_checksum_address(current_owner)}</code>'
            "</div>"
        )

        new_owner = st.text_input(
            "Alamat wallet penerima",
            placeholder="0x...",
            icon=":material/wallet:",
            key=f"{key}_new_owner",
        )
        confirmed = st.checkbox(
            "Saya memahami custody akan berpindah permanen.",
            key=f"{key}_confirm",
        )

        submitted = st.form_submit_button(
            "Alihkan kepemilikan",
            type="primary",
            width="stretch",
            icon=":material/hub:",
        )

    if int(current_status) in (2, 3):
        st.error(
            "Batch berstatus PROCESSED atau IN_TRANSIT tidak dapat "
            "ditransfer melalui custody. Gunakan alur Pengiriman."
        )
        return None

    if not submitted:
        return None

    if not new_owner or not Web3.is_address(new_owner):
        st.error("Alamat wallet penerima tidak valid.")
        return None

    receiver = Web3.to_checksum_address(new_owner)
    if receiver.lower() == current_owner.lower():
        st.error("Wallet penerima harus berbeda dari pemilik saat ini.")
        return None
    if not confirmed:
        st.error("Centang konfirmasi sebelum melanjutkan.")
        return None

    return {"token_id": int(token_id), "new_owner": receiver}


def render_ship_form(
    token_id: int,
    current_owner: str,
    pending_receiver: str,
    key: str = "ship_coffee",
) -> dict | None:
    with st.form(key, border=True):
        st.subheader("Konfirmasi pengiriman")
        st.caption(
            "Status batch akan berubah menjadi IN_TRANSIT dan NFT tetap "
            "dipegang pengirim sampai penerima mengonfirmasi."
        )
        st.html(
            '<div style="margin:.15rem 0 .7rem">'
            f'<span class="coffee-small coffee-muted">Pengirim</span><br>'
            f"<code>{Web3.to_checksum_address(current_owner)}</code>"
            "</div>"
        )

        receiver_address = st.text_input(
            "Wallet penerima / warehouse",
            placeholder="0x...",
            icon=":material/wallet:",
            key=f"{key}_receiver",
        )

        submitted = st.form_submit_button(
            "Kirim batch",
            type="primary",
            width="stretch",
            icon=":material/local_shipping:",
        )

    if not submitted:
        return None

    if not receiver_address or not Web3.is_address(receiver_address):
        st.error("Alamat wallet penerima tidak valid.")
        return None

    receiver = Web3.to_checksum_address(receiver_address)
    if receiver.lower() == current_owner.lower():
        st.error("Wallet penerima harus berbeda dari pengirim.")
        return None
    if pending_receiver and pending_receiver.lower() != "0x" + "0" * 40:
        st.error("Masih ada pengiriman yang belum diselesaikan untuk batch ini.")
        return None

    return {"token_id": int(token_id), "receiver": receiver}


def render_receive_form(
    token_id: int,
    current_owner: str,
    expected_receiver: str,
    key: str = "receive_coffee",
) -> dict | None:
    with st.form(key, border=True):
        st.subheader("Konfirmasi penerimaan")
        st.caption(
            "Konfirmasi ini memindahkan custody NFT kepada penerima dan "
            "mengubah status batch menjadi WAREHOUSED."
        )

        col1, col2 = st.columns(2)
        with col1:
            st.html(
                '<span class="coffee-small coffee-muted">Pengirim</span><br>'
                f"<code>{Web3.to_checksum_address(current_owner)}</code>"
            )
        with col2:
            st.html(
                '<span class="coffee-small coffee-muted">Penerima dituju</span><br>'
                f"<code>{Web3.to_checksum_address(expected_receiver)}</code>"
            )

        confirmed = st.checkbox(
            "Saya adalah penerima yang dituju dan sudah menerima batch.",
            key=f"{key}_confirm",
        )
        submitted = st.form_submit_button(
            "Terima batch",
            type="primary",
            width="stretch",
            icon=":material/inventory_2:",
        )

    if not submitted:
        return None
    if not confirmed:
        st.error("Centang konfirmasi sebelum melanjutkan.")
        return None

    return {"token_id": int(token_id)}


def render_address_input(
    label: str,
    key: str,
    help_text: str = "",
) -> str | None:
    address = st.text_input(
        label,
        placeholder="0x...",
        icon=":material/wallet:",
        help=help_text,
        key=key,
    )

    if address and not Web3.is_address(address):
        st.error("Format alamat tidak valid.")
        return None

    return Web3.to_checksum_address(address) if address else None


def render_token_id_input(label: str, key: str, default: int = 1) -> int:
    return st.number_input(
        label,
        min_value=1,
        value=default,
        step=1,
        key=key,
    )
