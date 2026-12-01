from functools import lru_cache
from html import escape

import streamlit as st

from services.blockchain import get_runtime_config
from ui.network import network_label, offline_hint
from utils.state import SessionState

from config.constants import (
    ACTION_META,
    APP_NAME,
    APP_TAGLINE,
    APP_VERSION,
    DARK_THEME_COLORS,
    EVENT_META,
    STATUS_COLORS,
    STATUS_LABELS,
    STATUS_META,
    STATUS_NAMES,
)
from ui.icons import icon, illustration
from utils.helpers import (
    format_address,
    format_number,
    format_relative_time,
    format_timestamp,
    humanize_action,
)


@lru_cache(maxsize=1)
def _styles() -> str:
    from config.constants import UI_DIR

    return (UI_DIR / "styles.css").read_text(encoding="utf-8")


def load_styles() -> None:
    st.html(f"<style>{_styles()}</style>")


def _highlight(headline: str, highlight: str | None) -> str:
    safe_headline = escape(headline)
    if not highlight:
        return safe_headline
    safe_highlight = escape(highlight)
    if safe_highlight not in safe_headline:
        return safe_headline
    return safe_headline.replace(
        safe_highlight,
        f"<em>{safe_highlight}</em>",
        1,
    )


def hero(
    *,
    headline: str,
    highlight: str | None = None,
    subtitle: str,
    chips: list[tuple[str, str, str]] | None = None,
    art: str = "hero-coffee.svg",
) -> None:
    chip_html = ""
    for chip_icon, label, value in chips or []:
        chip_html += (
            '<span class="coffee-hero-chip">'
            f"{icon(chip_icon, 14)}"
            f"<span>{escape(label)}</span>"
            f"<strong>{escape(value)}</strong>"
            "</span>"
        )

    st.html(
        '<section class="coffee-hero">'
        '<div class="coffee-hero-copy">'
        f'<h1 class="coffee-hero-title">{_highlight(headline, highlight)}</h1>'
        f'<p class="coffee-hero-subtitle">{escape(subtitle)}</p>'
        f'<div class="coffee-hero-meta">{chip_html}</div>'
        "</div>"
        f'<div class="coffee-hero-art">{illustration(art)}</div>'
        "</section>"
    )


def section_header(
    title: str,
    *,
    description: str | None = None,
) -> None:
    description_html = (
        f"<p>{escape(description)}</p>"
        if description
        else ""
    )
    st.html(
        '<div class="coffee-section-head"><div>'
        f"<h2>{escape(title)}</h2>{description_html}"
        "</div></div>"
    )


def kpi_card(
    *,
    label: str,
    value: str,
    note: str = "",
    icon_name: str = "Box",
    color: str = "#315C43",
    featured: bool = False,
) -> None:
    klass = "coffee-kpi featured" if featured else "coffee-kpi"
    st.html(
        f'<div class="{klass}" style="--kpi-color:{escape(color)}">'
        '<div class="coffee-kpi-top">'
        f'<span class="coffee-kpi-label">{escape(label)}</span>'
        f'<span class="coffee-kpi-icon">{icon(icon_name, 17)}</span>'
        "</div>"
        f'<div class="coffee-kpi-value">{escape(value)}</div>'
        f'<div class="coffee-kpi-note">{escape(note)}</div>'
        '<div class="coffee-kpi-accent"></div>'
        "</div>"
    )


def transaction_button(
    label: str,
    *,
    is_pending: bool = False,
    disabled: bool = False,
    key: str | None = None,
) -> bool:
    """Tombol aksi transaksi MetaMask dengan state loading/disabled."""
    if is_pending or disabled:
        st.button(
            f'<span class="coffee-loading"><span class="coffee-spinner"></span>{escape(label)}</span>',
            disabled=True,
            key=key,
        )
        return False
    return st.button(label, key=key)


def _status_code(status: int | str) -> int:
    if isinstance(status, int):
        return status
    if isinstance(status, str):
        if status.isdigit():
            return int(status)
        for code, name in STATUS_NAMES.items():
            if name == status:
                return code
    return -1


def status_badge(status: int | str, label: str | None = None) -> str:
    code = _status_code(status)
    meta = STATUS_META.get(code)
    if not meta:
        color = STATUS_COLORS["UNKNOWN"]
        text = label or "Tidak diketahui"
    else:
        color = meta["color"]
        text = label or meta["label"]

    return (
        f'<span class="coffee-status coffee-badge" style="--status-color:{color}">'
        '<span class="coffee-status-dot"></span>'
        f"{escape(text)}</span>"
    )


def stepper(status: int) -> None:
    code = max(0, min(6, int(status)))
    steps = []

    for step_code in range(7):
        meta = STATUS_META[step_code]
        classes = ["coffee-step"]
        if step_code < code:
            classes.append("is-complete")
        elif step_code == code:
            classes.append("is-current")

        marker = (
            icon("Check", 13)
            if step_code < code
            else str(step_code + 1)
        )
        steps.append(
            f'<div class="{" ".join(classes)}" style="--step-color:{meta["color"]}">'
            f'<span class="coffee-step-dot">{marker}</span>'
            f'<span class="coffee-step-label">{escape(meta["label"])}</span>'
            "</div>"
        )

    st.html(f'<div class="coffee-stepper">{"".join(steps)}</div>')


def timeline(history: list[dict]) -> None:
    if not history:
        note("Belum ada riwayat on-chain untuk batch ini.")
        return

    items = []
    for entry in history:
        action = entry.get("action", "")
        meta = ACTION_META.get(
            action,
            {
                "label": humanize_action(action),
                "icon": "History",
                "color": "#8B8178",
            },
        )
        actor = format_address(entry.get("actor", ""), 5)
        timestamp = int(entry.get("timestamp", 0))
        items.append(
            '<li class="coffee-timeline-item">'
            f'<span class="coffee-timeline-marker" style="--timeline-color:{meta["color"]}">'
            f'{icon(meta["icon"], 14)}</span>'
            "<div>"
            f'<div class="coffee-timeline-title">{escape(meta["label"])}</div>'
            '<div class="coffee-timeline-meta">'
            f"<span>{escape(actor)}</span><span>·</span>"
            f"<span>{escape(format_timestamp(timestamp))}</span>"
            f"<span>·</span><span>{escape(format_relative_time(timestamp))}</span>"
            "</div></div></li>"
        )

    st.html(f'<ul class="coffee-timeline">{"".join(items)}</ul>')


def _event_title(event: dict) -> tuple[str, str]:
    event_name = event.get("event", "")
    args = event.get("args", {})
    token_id = event.get("token_id")

    if event_name == "BatchCreated":
        coffee_name = args.get("coffeeName", "")
        return (
            f"Batch #{token_id} dibuat",
            f"{coffee_name} tercatat on-chain",
        )

    if event_name == "StatusUpdated":
        old_status = int(args.get("oldStatus", 0))
        new_status = int(args.get("newStatus", 0))
        return (
            f"Batch #{token_id} · {STATUS_LABELS.get(new_status, 'Status baru')}",
            f"Dari {STATUS_LABELS.get(old_status, '-')}",
        )

    if event_name == "CoffeeShipped":
        return (
            f"Batch #{token_id} dikirim",
            f"Penerima {format_address(args.get('receiver', ''), 5)}",
        )

    if event_name == "CoffeeReceived":
        return (
            f"Batch #{token_id} diterima",
            f"Oleh {format_address(args.get('receiver', ''), 5)}",
        )

    if event_name == "CustodyTransferred":
        return (
            f"Custody batch #{token_id} dialihkan",
            f"Ke {format_address(args.get('newOwner', ''), 5)}",
        )

    if event_name == "Transfer":
        return (
            f"NFT #{token_id} berpindah",
            f"Ke {format_address(args.get('to', ''), 5)}",
        )

    return (
        EVENT_META.get(event_name, {}).get("label", humanize_action(event_name)),
        f"Batch #{token_id}",
    )


def activity_list(events: list[dict], empty_text: str = "Belum ada aktivitas.") -> None:
    if not events:
        note(empty_text)
        return

    rows = []
    for event in events:
        meta = EVENT_META.get(
            event.get("event", ""),
            {"icon": "History", "color": "#8B8178"},
        )
        title, subtitle = _event_title(event)
        rows.append(
            '<div class="coffee-activity-row">'
            f'<span class="coffee-activity-icon" style="--activity-color:{meta["color"]}">'
            f'{icon(meta["icon"], 15)}</span>'
            "<div>"
            f'<div class="coffee-activity-title">{escape(title)}</div>'
            f'<div class="coffee-activity-meta">{escape(subtitle)}</div>'
            "</div>"
            f'<span class="coffee-activity-time">{escape(format_relative_time(event.get("timestamp", 0)))}</span>'
            "</div>"
        )

    st.html(f'<div class="coffee-activity">{"".join(rows)}</div>')


def batch_card(batch: dict) -> None:
    status_code = int(batch.get("status", 0))
    owner = format_address(batch.get("owner", ""), 5)
    token_id = batch.get("token_id", "")
    name = escape(batch.get("coffee_name", ""))
    origin = escape(batch.get("origin", ""))
    quantity = escape(format_number(batch.get("quantity", 0)))
    created = escape(format_timestamp(batch.get("created_at", 0)))

    st.html(
        '<article class="coffee-batch-card">'
        '<div class="coffee-batch-top">'
        f'<span class="coffee-batch-id">BATCH #{escape(str(token_id))}</span>'
        f"{status_badge(status_code)}"
        "</div>"
        f'<h3 class="coffee-batch-name">{name}</h3>'
        f'<div class="coffee-batch-origin">{icon("MapPin", 13)} {origin}</div>'
        '<div class="coffee-batch-meta">'
        f"<div><span>Jumlah</span><strong>{quantity} kg</strong></div>"
        f"<div><span>Pemilik</span><strong>{escape(owner)}</strong></div>"
        f"<div><span>Dibuat</span><strong>{created}</strong></div>"
        f"<div><span>Token ID</span><strong>#{escape(str(token_id))}</strong></div>"
        "</div></article>"
    )


def empty_state(
    title: str,
    text: str,
    *,
    art: str = "empty-batch.svg",
) -> None:
    art_html = illustration(art)
    if not art_html:
        art_html = (
            '<span class="coffee-empty-icon">'
            f"{icon('Coffee', 48)}"
            "</span>"
        )
    st.html(
        '<div class="coffee-empty">'
        f"{art_html}"
        f'<h3 class="coffee-empty-title">{escape(title)}</h3>'
        f'<p class="coffee-empty-text">{escape(text)}</p>'
        "</div>"
    )


def note(text: str, *, kind: str = "info") -> None:
    colors = {
        "info": "#477B9D",
        "success": "#32805A",
        "warning": "#C58B36",
        "error": "#B94B43",
    }
    icons = {
        "info": "Alert",
        "success": "Check",
        "warning": "Alert",
        "error": "Alert",
    }
    color = colors.get(kind, colors["info"])
    st.html(
        f'<div class="coffee-note" style="--note-color:{color}">'
        f"{icon(icons.get(kind, 'Alert'), 15)}"
        f"<span>{escape(text)}</span>"
        "</div>"
    )


def address_chip(address: str) -> str:
    if not address:
        return '<span class="coffee-muted">-</span>'
    return (
        f'<span class="coffee-address" title="{escape(address)}">'
        f"{escape(format_address(address, 6))}</span>"
    )


def detail_item(label: str, value_html: str) -> None:
    st.html(
        '<div style="padding:.55rem 0;border-bottom:1px solid var(--color-sand)">'
        '<div style="color:var(--color-text-secondary);opacity:.55;font-size:.68rem;'
        'font-weight:600;letter-spacing:.07em;text-transform:uppercase;'
        f'margin-bottom:.22rem">{escape(label)}</div>'
        f'<div style="color:var(--color-text-primary);font-size:.88rem;line-height:1.45">{value_html}</div>'
        "</div>"
    )


def batch_table(rows: list[dict], *, limit: int = 6) -> None:
    """Compact batch overview with a real 'Buka' action on every row."""
    st.html(
        '<div class="coffee-batch-table">'
        '<div class="coffee-batch-table-head">'
        f'<span>{escape("Batch")}</span><span>{escape("Status")}</span><span>{escape("Aksi")}</span>'
        "</div>"
    )
    if not rows:
        st.html(
            '<div class="coffee-batch-table-empty">'
            "Belum ada batch yang tercatat di jaringan ini."
            "</div></div>"
        )
        return

    for batch in list(rows)[:limit]:
        token_id = int(batch["token_id"])
        cols = st.columns([2.4, 1.1, 0.7], vertical_alignment="center")
        with cols[0]:
            st.markdown(
                f'<span class="coffee-batch-table-id">#{token_id}</span> '
                f'<strong>{escape(str(batch.get("coffee_name", "")))}</strong>',
                unsafe_allow_html=True,
            )
        with cols[1]:
            st.markdown(
                status_badge(int(batch.get("status", 0))),
                unsafe_allow_html=True,
            )
        with cols[2]:
            if st.button(
                "Buka",
                key=f"batch_table_open_{token_id}",
                icon=":material/arrow_forward:",
                width="stretch",
            ):
                SessionState.set_selected_token(token_id)
                st.switch_page("app_pages/detail_kopi.py")
    st.html("</div>")


def network_card(
    *,
    connected: bool,
    chain_id: int | None,
    block_number: int | None,
    contract_address: str = "",
) -> None:
    if connected:
        value = network_label(chain_id)
        meta = f"Chain {chain_id} · Blok #{format_number(block_number or 0)}"
        dot_class = "coffee-sidebar-dot"
    else:
        value = "Node belum aktif"
        meta = "Jalankan npx hardhat node"
        dot_class = "coffee-sidebar-dot is-offline"

    contract_html = (
        f'<div class="coffee-sidebar-meta">{escape(format_address(contract_address, 5))}</div>'
        if contract_address
        else ""
    )

    st.html(
        '<div class="coffee-sidebar-card">'
        f'<div class="coffee-sidebar-title">{icon("Network", 13)} Jaringan</div>'
        f'<div class="coffee-sidebar-value"><span class="{dot_class}"></span>{escape(value)}</div>'
        f'<div class="coffee-sidebar-meta">{escape(meta)}</div>'
        f"{contract_html}"
        "</div>"
    )


def wallet_sidebar(account: str, chain_id: str) -> None:
    if account:
        value = format_address(account, 5)
        meta = f"Chain {int(chain_id, 16) if chain_id.startswith('0x') else chain_id}"
        dot_class = "coffee-sidebar-dot"
    else:
        value = "Belum terhubung"
        meta = "Gunakan panel MetaMask"
        dot_class = "coffee-sidebar-dot is-offline"

    st.html(
        '<div class="coffee-sidebar-card">'
        f'<div class="coffee-sidebar-title">{icon("Wallet", 13)} Wallet</div>'
        f'<div class="coffee-sidebar-value"><span class="{dot_class}"></span>{escape(value)}</div>'
        f'<div class="coffee-sidebar-meta">{escape(meta)}</div>'
        "</div>"
    )


def page_footer() -> None:
    st.html(
        '<div class="coffee-footnote">'
        f"<span>{escape(APP_NAME)} · v{escape(APP_VERSION)}</span>"
        f"<span>{escape(APP_TAGLINE)}</span>"
        "</div>"
    )


def render_receipt_card(
    *,
    block_number: int | None = None,
    gas_used: int | None = None,
    tx_hash: str | None = None,
    contract_address: str = "",
) -> None:
    """Kartu bukti transaksi on-chain (block, gas, tx hash)."""
    rows = []
    if block_number is not None:
        rows.append(
            f'<div class="coffee-receipt-row">'
            f'<span class="coffee-receipt-label">Block</span>'
            f'<span class="coffee-receipt-value">#{format_number(block_number)}</span>'
            "</div>"
        )
    if gas_used is not None:
        rows.append(
            f'<div class="coffee-receipt-row">'
            f'<span class="coffee-receipt-label">Gas digunakan</span>'
            f'<span class="coffee-receipt-value">{format_number(gas_used)}</span>'
            "</div>"
        )
    if tx_hash:
        rows.append(
            f'<div class="coffee-receipt-row">'
            f'<span class="coffee-receipt-label">Transaction Reference</span>'
            f'<span class="coffee-receipt-value">{escape(tx_hash)}</span>'
            "</div>"
        )
    if contract_address:
        rows.append(
            f'<div class="coffee-receipt-row">'
            f'<span class="coffee-receipt-label">Contract</span>'
            f'<span class="coffee-receipt-value">{escape(format_address(contract_address, 5))}</span>'
            "</div>"
        )

    st.html(
        f'<div class="coffee-receipt">'
        f'<div class="coffee-receipt-title">Bukti Transaksi On-Chain</div>'
        f'{"".join(rows)}'
        "</div>"
    )


def illustration_card(
    name: str,
    *,
    featured: bool = False,
) -> None:
    klass = "coffee-illustration featured" if featured else "coffee-illustration"
    art_html = illustration(name)
    if not art_html:
        return
    st.html(f'<div class="{klass}">{art_html}</div>')


def network_unavailable(error: str) -> None:
    try:
        production = bool(get_runtime_config()["production"])
    except Exception:
        production = False
    st.html(
        '<div class="coffee-empty">'
        f'<div class="coffee-empty-icon-large">{icon("Network", 26)}</div>'
        '<h3 class="coffee-empty-title">Blockchain belum tersedia</h3>'
        f'<p class="coffee-empty-text">{escape(offline_hint(production))}</p>'
        f'<p class="coffee-small coffee-muted" style="margin-top:.6rem">{escape(error)}</p>'
        "</div>"
    )
