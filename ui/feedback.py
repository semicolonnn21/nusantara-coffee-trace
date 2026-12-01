import re
from html import escape

import streamlit as st

from components.wallet import get_tx_hash, wait_for_receipt
from services.blockchain import get_runtime_config
from ui.icons import icon
from ui.network import offline_hint
from utils.helpers import format_hash, format_number
from utils.state import SessionState

_FLASH_ICONS = {
    "success": "Check",
    "error": "Alert",
    "warning": "Alert",
    "info": "Alert",
}

_FLASH_COLORS = {
    "success": "#32805A",
    "error": "#B94B43",
    "warning": "#C58B36",
    "info": "#477B9D",
}


def render_flash() -> None:
    flash = SessionState.pop_flash()
    if not flash:
        return

    kind = flash.get("kind", "info")
    message = flash.get("message", "")
    st.html(
        f'<div class="coffee-flash is-{escape(kind)}">'
        f'<span class="coffee-flash-icon">{icon(_FLASH_ICONS.get(kind, "Alert"), 16)}</span>'
        f"<span>{escape(message)}</span>"
        "</div>"
    )


def friendly_error(error) -> str:
    message = str(error or "Terjadi kesalahan yang tidak diketahui.")

    if isinstance(getattr(error, "args", None), tuple) and error.args:
        first = error.args[0]
        if isinstance(first, dict):
            message = first.get("message", message)

    if "execution reverted:" in message:
        message = message.split("execution reverted:", 1)[1].strip()
    if "VM Exception while processing transaction:" in message:
        message = message.split(
            "VM Exception while processing transaction:",
            1,
        )[1].strip()
    if message.startswith("reverted with reason string "):
        message = message.split("reverted with reason string ", 1)[1].strip()

    message = re.sub(r"https?://\S+", "<alamat RPC>", message).strip(" '\"")

    lowered = message.lower()
    if "nonce too low" in lowered:
        return "Nonce transaksi sudah digunakan. Muat ulang halaman lalu coba lagi."
    if "insufficient funds" in lowered:
        return "Saldo akun tidak cukup untuk membayar gas transaksi."
    if "user rejected" in lowered or "user denied" in lowered:
        return "Transaksi dibatalkan melalui MetaMask."
    if "already known" in lowered:
        return "Transaksi yang sama sudah dikirim dan sedang menunggu konfirmasi."
    if "timeout" in lowered:
        return "Waktu tunggu konfirmasi transaksi habis. Periksa status transaksi di blockchain."
    if "connection" in lowered or "connect" in lowered:
        try:
            production = bool(get_runtime_config()["production"])
        except Exception:
            production = False
        return f"Koneksi ke jaringan blockchain terputus. {offline_hint(production)}"

    if len(message) > 420:
        message = message[:419] + "…"

    detail = message or "Transaksi gagal diproses."
    return f"{detail} Periksa jaringan dan coba lagi."


def set_error_flash(message: str) -> None:
    SessionState.set_flash(message, "error")


def process_pending_transaction(w3, result) -> dict | None:
    pending = SessionState.get_pending_action()
    if not pending:
        return None

    request_id = pending.get("request_id", "")
    tx_hash = get_tx_hash(result, request_id)
    if not tx_hash:
        return None

    if SessionState.is_tx_processed(request_id, tx_hash):
        SessionState.clear_pending_action()
        return None

    try:
        with st.spinner("Menunggu konfirmasi transaksi di blockchain…"):
            receipt = wait_for_receipt(w3, tx_hash, timeout=120)
    except Exception as error:
        SessionState.mark_tx_processed(request_id, tx_hash)
        SessionState.clear_pending_action()
        SessionState.set_flash(friendly_error(error), "error")
        return {
            "ok": False,
            "receipt": None,
            "pending": pending,
            "tx_hash": tx_hash,
            "error": friendly_error(error),
        }

    SessionState.mark_tx_processed(request_id, tx_hash)

    if int(getattr(receipt, "status", 0)) != 1:
        SessionState.clear_pending_action()
        SessionState.set_flash(
            "Transaksi gagal dieksekusi oleh smart contract.",
            "error",
        )
        return {
            "ok": False,
            "receipt": receipt,
            "pending": pending,
            "tx_hash": tx_hash,
            "error": "Transaksi gagal dieksekusi oleh smart contract.",
        }

    SessionState.clear_pending_action()
    SessionState.set_flash(
        pending.get("success_message", "Transaksi berhasil."),
        "success",
    )
    return {
        "ok": True,
        "receipt": receipt,
        "pending": pending,
        "tx_hash": tx_hash,
        "error": "",
    }


def get_created_token_id(batch_service, receipt) -> int | None:
    try:
        logs = batch_service.contract.events.BatchCreated().process_receipt(receipt)
    except Exception:
        return None

    for log in logs:
        token_id = log.get("args", {}).get("tokenId")
        if token_id is not None:
            return int(token_id)
    return None


def render_receipt_card(tx_hash: str, receipt) -> None:
    status = int(getattr(receipt, "status", 0))
    block_number = int(getattr(receipt, "blockNumber", 0))
    gas_used = int(getattr(receipt, "gasUsed", 0))
    status_label = "Berhasil" if status == 1 else "Gagal"
    accent = "#32805A" if status == 1 else "#B94B43"

    st.html(
        '<div class="coffee-card" style="margin-top:.7rem">'
        '<div style="display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap">'
        "<div>"
        '<div class="coffee-eyebrow" style="margin-bottom:.2rem">Bukti on-chain</div>'
        f'<div style="font-weight:600;font-size:.95rem">Transaksi {escape(status_label.lower())}</div>'
        "</div>"
        f'<span class="coffee-status" style="--status-color:{accent}">'
        f'<span class="coffee-status-dot"></span>{escape(status_label)}</span>'
        "</div>"
        '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));'
        'gap:.7rem;margin-top:.8rem;padding-top:.7rem;border-top:1px solid var(--color-sand)">'
        f"<div><span class=\"coffee-small coffee-muted\">Blok</span><div>{format_number(block_number)}</div></div>"
        f"<div><span class=\"coffee-small coffee-muted\">Gas digunakan</span><div>{format_number(gas_used)}</div></div>"
        f"<div><span class=\"coffee-small coffee-muted\">Hash</span><div class=\"coffee-mono\">{escape(format_hash(tx_hash, 8))}</div></div>"
        "</div></div>"
    )


def show_pending_note(action_label: str) -> None:
    st.html(
        '<div class="coffee-note" style="--note-color:#C49A54;margin-bottom:.7rem">'
        f'{icon("Wallet", 15)}'
        f"<span>Transaksi <strong>{escape(action_label)}</strong> sedang menunggu konfirmasi. "
        "Gunakan panel MetaMask di bawah untuk menyelesaikannya.</span>"
        "</div>"
    )
