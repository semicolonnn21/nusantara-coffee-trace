import altair as alt
import pandas as pd
import streamlit as st

from config.constants import STATUS_COLORS, STATUS_LABELS, STATUS_NAMES, STATUS_ORDER
from services.authorization import can_perform, current_user
from ui.network import network_label
from utils.state import SessionState
from ui.components import (
    activity_list,
    batch_table,
    empty_state,
    hero,
    illustration_card,
    kpi_card,
    network_unavailable,
    note,
    section_header,
)
from ui.page_utils import get_service_or_stop, page_header, wallet_heading
from ui.transactions import render_wallet
from utils.helpers import format_address, format_number
from services.authorization import require_page_access

require_page_access()
service, network = get_service_or_stop()

try:
    stats = service.get_stats()
    recent_activity = service.get_recent_activity(limit=6)
except Exception as error:
    from ui.feedback import friendly_error

    network_unavailable(friendly_error(error))
    st.stop()

hero(
    headline="Setiap biji kopi punya cerita.",
    highlight="cerita.",
    subtitle=(
        "Catat perjalanan kopi dari kebun ke cangkir dalam satu riwayat "
        "yang transparan, permanen, dan dapat diverifikasi siapa saja."
    ),
    chips=[
        ("Network", "Jaringan", network_label(stats["chain_id"])),
        ("Hash", "Blok", f"#{format_number(stats['latest_block'])}"),
        ("Coffee", "Batch on-chain", format_number(stats["total_batches"])),
    ],
)

section_header("Ringkasan operasional", description="Posisi batch kopi yang tercatat di jaringan saat ini.")

kpi_cols = st.columns(4)
with kpi_cols[0]:
    kpi_card(
        label="Total batch",
        value=format_number(stats["total_batches"]),
        note="NFT kopi tercatat",
        icon_name="Box",
        color="#315C43",
        featured=True,
    )
with kpi_cols[1]:
    kpi_card(
        label="Total volume",
        value=f"{format_number(stats['total_quantity'])} kg",
        note="Akumulasi seluruh batch",
        icon_name="Box",
        color="#79513A",
    )
with kpi_cols[2]:
    kpi_card(
        label="Batch aktif",
        value=format_number(stats["active_batches"]),
        note="Belum berstatus terjual",
        icon_name="Sprout",
        color="#315C43",
    )
with kpi_cols[3]:
    kpi_card(
        label="Terjual",
        value=format_number(stats["sold_batches"]),
        note="Selesai di jalur retail",
        icon_name="Check",
        color="#315C43",
    )

section_header("Batch terbaru", description="Batch kopi yang paling baru tercatat di jaringan.")
all_batches = service.get_all_batches()
batch_table(all_batches)
st.page_link(
    "app_pages/daftar_batch.py",
    label="Lihat semua →",
    icon=":material/inventory_2:",
)

left, right = st.columns([1.7, 1], gap="large")

with left:
    with st.container(border=True):
        chart_head, chart_note = st.columns([1.6, 1])
        with chart_head:
            st.markdown("### Distribusi status")
            st.caption("Jumlah batch pada setiap tahap rantai pasok.")
        with chart_note:
            st.html(
                '<div style="text-align:right;padding-top:.35rem">'
                f'<span class="coffee-chip">Dalam pengiriman · '
                f'<strong>{format_number(stats["in_transit"])}</strong></span>'
                "</div>"
            )

        chart_rows = []
        for code in STATUS_ORDER:
            name = STATUS_NAMES[code]
            chart_rows.append(
                {
                    "status_name": name,
                    "label": STATUS_LABELS[code],
                    "jumlah": int(stats["status_counts"].get(name, 0)),
                    "urutan": code,
                }
            )

        chart_df = pd.DataFrame(chart_rows)

        if int(chart_df["jumlah"].sum()) == 0:
            st.html(
                '<div style="min-height:230px;display:flex;align-items:center;'
                 'justify-content:center;color:var(--color-text-secondary);'
                'font-size:.85rem">Belum ada data batch untuk divisualisasikan.</div>'
            )
        else:
            color_scale = alt.Scale(
                domain=[STATUS_NAMES[code] for code in STATUS_ORDER],
                range=[STATUS_COLORS[STATUS_NAMES[code]] for code in STATUS_ORDER],
            )
            chart = (
                alt.Chart(chart_df)
                .mark_bar(cornerRadiusEnd=5, size=18)
                .encode(
                    y=alt.Y(
                        "label:N",
                        sort=[STATUS_LABELS[code] for code in STATUS_ORDER],
                        title=None,
                        axis=alt.Axis(labelLimit=180),
                    ),
                    x=alt.X(
                        "jumlah:Q",
                        title="Jumlah batch",
                        axis=alt.Axis(tickMinStep=1),
                    ),
                    color=alt.Color(
                        "status_name:N",
                        scale=color_scale,
                        legend=None,
                    ),
                    tooltip=[
                        alt.Tooltip("label:N", title="Status"),
                        alt.Tooltip("jumlah:Q", title="Batch"),
                    ],
                )
                .properties(height=280)
            )
            st.altair_chart(chart, width="stretch", theme="streamlit")

with right:
    wallet_heading("Wallet & konfirmasi")
    render_wallet(service, key="wallet_dashboard")

    with st.container(border=True):
        st.markdown("### Jaringan")
        st.caption("Status koneksi kontrak traceability.")
        st.html(
            '<div style="display:grid;gap:.55rem;margin-top:.35rem">'
            '<div><span class="coffee-small coffee-muted">Chain ID</span>'
            f'<div>{network_label(network["chain_id"])} · Chain {format_number(network["chain_id"])}</div></div>'
            '<div><span class="coffee-small coffee-muted">Blok terbaru</span>'
            f'<div>#{format_number(network["block_number"])}</div></div>'
            '<div><span class="coffee-small coffee-muted">Kontrak</span>'
            f'<div class="coffee-mono">{format_address(network["contract_address"], 6)}</div></div>'
            "</div>"
        )
        if st.button(
            "Muat ulang data",
            icon=":material/refresh:",
            width="stretch",
        ):
            SessionState.set_flash("Data dashboard berhasil dimuat ulang.")
            st.rerun()

section_header(
    "Aktivitas terbaru",
    description="Event kontrak terakhir yang tercatat pada blockchain.",
)

if recent_activity:
    latest = recent_activity[0]
    st.caption(
        f"Aktivitas terakhir: {latest.get('event_label', 'Event on-chain')} "
        f"· blok #{format_number(latest.get('block', 0))}"
    )
else:
    note("Belum ada aktivitas on-chain yang tercatat.")

if stats["total_batches"] == 0:
    viewer = current_user()
    if viewer is not None and can_perform(viewer, "create_batch"):
        empty_state(
            "Belum ada batch kopi",
            "Tambah batch pertama untuk memulai riwayat yang bisa dilacak sampai ke konsumen.",
        )
    else:
        empty_state(
            "Belum ada batch yang bisa dilihat",
            "Batch akan muncul di sini setelah dibuat oleh petani.",
        )

section_header("Akses cepat", description="Lanjutkan pekerjaan dari data yang sedang ditampilkan.")
action_cols = st.columns(3)
with action_cols[0]:
    if st.button(
        "Tambah batch",
        icon=":material/add_circle:",
        type="primary",
        width="stretch",
    ):
        st.switch_page("app_pages/tambah_batch.py")
with action_cols[1]:
    if st.button(
        "Lihat semua batch",
        icon=":material/inventory_2:",
        width="stretch",
    ):
        st.switch_page("app_pages/daftar_batch.py")
with action_cols[2]:
    if st.button(
        "Riwayat transaksi",
        icon=":material/receipt_long:",
        width="stretch",
    ):
        st.switch_page("app_pages/transaksi.py")
