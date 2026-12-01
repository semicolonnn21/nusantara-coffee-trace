import json

import pandas as pd
import streamlit as st

from config.constants import EVENT_META, EVENT_NAMES, STATUS_LABELS
from ui.components import empty_state, network_unavailable, note, section_header
from ui.feedback import friendly_error
from ui.network import network_label
from ui.page_utils import get_service_or_stop, page_header
from utils.helpers import (
    format_address,
    format_iso_timestamp,
    format_number,
    format_timestamp,
)
from services.authorization import require_page_access

require_page_access()
service, network = get_service_or_stop()

page_header(
    "Riwayat Transaksi",
    "Semua event yang dipancarkan smart contract, dari mint hingga "
    "perpindahan custody terakhir.",
)

try:
    events = service.get_all_events(limit=1000)
except Exception as error:
    network_unavailable(friendly_error(error))
    st.stop()


def event_summary(event: dict) -> str:
    event_name = event.get("event", "")
    args = event.get("args", {})

    if event_name == "BatchCreated":
        return str(args.get("coffeeName", ""))
    if event_name == "StatusUpdated":
        old_status = int(args.get("oldStatus", 0))
        new_status = int(args.get("newStatus", 0))
        return f"{STATUS_LABELS.get(old_status, old_status)} → {STATUS_LABELS.get(new_status, new_status)}"
    if event_name == "CoffeeShipped":
        return f"{format_address(args.get('sender', ''), 4)} → {format_address(args.get('receiver', ''), 4)}"
    if event_name == "CoffeeReceived":
        return f"{format_address(args.get('sender', ''), 4)} → {format_address(args.get('receiver', ''), 4)}"
    if event_name == "CustodyTransferred":
        return f"{format_address(args.get('previousOwner', ''), 4)} → {format_address(args.get('newOwner', ''), 4)}"
    if event_name == "Transfer":
        return f"{format_address(args.get('from', ''), 4)} → {format_address(args.get('to', ''), 4)}"

    return ""


with st.container(border=True):
    filter_cols = st.columns([0.8, 1.4, 1.4, 0.8])

    with filter_cols[0]:
        token_filter = st.number_input(
            "Token ID",
            min_value=0,
            value=0,
            step=1,
            help="Isi 0 untuk menampilkan semua token.",
        )

    with filter_cols[1]:
        event_filter = st.multiselect(
            "Jenis event",
            options=[EVENT_META[name]["label"] for name in EVENT_NAMES],
            placeholder="Semua event",
        )

    with filter_cols[2]:
        search = st.text_input(
            "Cari",
            placeholder="Alamat, hash transaksi, atau detail",
            icon=":material/search:",
        )

    with filter_cols[3]:
        row_limit = st.selectbox(
            "Tampilkan",
            options=[50, 100, 250, 500],
            index=1,
        )

filtered = events

if int(token_filter) > 0:
    filtered = [
        event
        for event in filtered
        if event.get("token_id") == int(token_filter)
    ]

if event_filter:
    labels = set(event_filter)
    filtered = [
        event
        for event in filtered
        if EVENT_META.get(event.get("event", ""), {}).get("label") in labels
    ]

if search.strip():
    keyword = search.strip().lower()
    filtered = [
        event
        for event in filtered
        if keyword in event.get("transaction", "").lower()
        or keyword in str(event.get("actor", "")).lower()
        or keyword in str(event.get("from", "")).lower()
        or keyword in str(event.get("to", "")).lower()
        or keyword in event_summary(event).lower()
        or keyword in str(event.get("token_id", "")).lower()
    ]

filtered = filtered[: int(row_limit)]

section_header(
    f"Event log: {format_number(len(filtered))} event ditampilkan",
    description=(
        f"Dari total {format_number(len(events))} event. "
        f"Jaringan {network_label(network['chain_id'])} · Chain {network['chain_id']}."
    ),
)

pending = st.session_state.get("pending_action")
if pending:
    note(
        "Ada transaksi yang menunggu konfirmasi MetaMask. Buka halaman "
        "aksi terkait untuk menyelesaikannya.",
        kind="warning",
    )

if not events:
    empty_state(
        "Belum ada transaksi",
        "Event akan muncul di sini setelah batch pertama dibuat.",
    )
elif not filtered:
    note("Tidak ada event yang sesuai dengan filter.", kind="info")
else:
    rows = []
    for event in filtered:
        rows.append(
            {
                "Blok": int(event["block"]),
                "Waktu": format_timestamp(event["timestamp"]),
                "Event": [
                    EVENT_META.get(event["event"], {}).get(
                        "label",
                        event["event"],
                    )
                ],
                "Token": (
                    f"#{event['token_id']}"
                    if event.get("token_id") is not None
                    else "-"
                ),
                "Aktor": format_address(event.get("actor", ""), 5),
                "Transaksi": f"{event['transaction'][:10]}…{event['transaction'][-6:]}",
                "Detail": event_summary(event),
            }
        )

    dataframe = pd.DataFrame(rows)
    event_colors = [
        EVENT_META[name]["color"]
        for name in EVENT_NAMES
    ]
    selection = st.dataframe(
        dataframe,
        hide_index=True,
        width="stretch",
        height=430,
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "Blok": st.column_config.NumberColumn("Blok", width="small"),
            "Waktu": st.column_config.TextColumn("Waktu", width="medium"),
            "Event": st.column_config.MultiselectColumn(
                "Event",
                options=[EVENT_META[name]["label"] for name in EVENT_NAMES],
                color=event_colors,
                disabled=True,
                width="medium",
            ),
            "Token": st.column_config.TextColumn("Token", width="small"),
            "Aktor": st.column_config.TextColumn("Aktor", width="small"),
            "Transaksi": st.column_config.TextColumn("Transaksi", width="medium"),
            "Detail": st.column_config.TextColumn("Detail", width="large"),
        },
        key="transaction_table",
    )

    selected_rows = getattr(getattr(selection, "selection", None), "rows", [])
    if selected_rows:
        selected_event = filtered[selected_rows[0]]
        st.markdown("#### Detail event")
        st.html(
            '<div class="coffee-card" style="margin-bottom:.7rem">'
            f'<div style="display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap">'
            f'<div><span class="coffee-small coffee-muted">Blok</span>'
            f'<div>#{format_number(selected_event["block"])}</div></div>'
            f'<div><span class="coffee-small coffee-muted">Waktu</span>'
            f'<div>{format_timestamp(selected_event["timestamp"])}</div></div>'
            f'<div><span class="coffee-small coffee-muted">Token</span>'
            f'<div>#{selected_event.get("token_id", "-")}</div></div>'
            f'<div><span class="coffee-small coffee-muted">Aktor</span>'
            f'<div class="coffee-mono">{format_address(selected_event.get("actor", ""), 6)}</div></div>'
            "</div></div>"
        )
        st.code(selected_event["transaction"], language=None, wrap_lines=True)
        with st.expander("Argumen event", expanded=True):
            st.code(
                json.dumps(
                    selected_event.get("args", {}),
                    indent=2,
                    ensure_ascii=False,
                    default=str,
                ),
                language="json",
                wrap_lines=True,
            )

    csv_rows = [
        {
            "block": event["block"],
            "timestamp_wib": format_timestamp(event["timestamp"]),
            "timestamp_iso": format_iso_timestamp(event["timestamp"]),
            "event": event["event"],
            "token_id": event.get("token_id"),
            "actor": event.get("actor", ""),
            "from": event.get("from", ""),
            "to": event.get("to", ""),
            "transaction": event["transaction"],
            "args": json.dumps(event.get("args", {}), ensure_ascii=False, default=str),
        }
        for event in filtered
    ]
    csv_data = pd.DataFrame(csv_rows).to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        "Unduh CSV",
        data=csv_data,
        file_name="nusantara_coffee_events.csv",
        mime="text/csv",
        icon=":material/download:",
        width="stretch",
    )
