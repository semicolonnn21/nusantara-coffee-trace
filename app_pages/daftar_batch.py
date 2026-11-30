import pandas as pd
import streamlit as st

from config.constants import STATUS_COLORS, STATUS_LABELS, STATUS_ORDER
from ui.components import batch_card, empty_state, note, section_header
from ui.page_utils import get_service_or_stop, open_token, page_header
from utils.helpers import format_address, format_number, format_short_timestamp
from services.authorization import require_page_access

require_page_access()
service, network = get_service_or_stop()

try:
    batches = service.get_all_batches()
except Exception as error:
    from ui.components import network_unavailable
    from ui.feedback import friendly_error

    network_unavailable(friendly_error(error))
    st.stop()

page_header(
    "Daftar Batch Kopi",
    "Telusuri seluruh batch yang tercatat, filter berdasarkan status, "
    "dan buka detail perjalanannya.",
)

with st.container(border=True):
    search_col, status_col, sort_col = st.columns([1.6, 1.2, 0.9])

    with search_col:
        search = st.text_input(
            "Cari batch",
            placeholder="Nama kopi, asal, atau token ID",
            icon=":material/search:",
        )

    with status_col:
        selected_statuses = st.multiselect(
            "Status",
            options=[STATUS_LABELS[code] for code in STATUS_ORDER],
            placeholder="Semua status",
        )

    with sort_col:
        sort_option = st.selectbox(
            "Urutkan",
            options=["Terbaru", "Terlama", "Nama A-Z", "Status"],
        )

filtered = batches
if search.strip():
    keyword = search.strip().lower()
    filtered = [
        batch
        for batch in filtered
        if keyword in batch["coffee_name"].lower()
        or keyword in batch["origin"].lower()
        or keyword in str(batch["token_id"])
    ]

if selected_statuses:
    allowed_codes = {
        code
        for code in STATUS_ORDER
        if STATUS_LABELS[code] in selected_statuses
    }
    filtered = [
        batch for batch in filtered if batch["status"] in allowed_codes
    ]

if sort_option == "Terbaru":
    filtered = sorted(filtered, key=lambda item: (item["created_at"], item["token_id"]), reverse=True)
elif sort_option == "Terlama":
    filtered = sorted(filtered, key=lambda item: (item["created_at"], item["token_id"]))
elif sort_option == "Nama A-Z":
    filtered = sorted(filtered, key=lambda item: item["coffee_name"].lower())
elif sort_option == "Status":
    filtered = sorted(filtered, key=lambda item: item["status"])

section_header(
    f"Hasil pencarian: {format_number(len(filtered))} batch ditemukan",
    description="Pilih kartu atau baris tabel untuk membuka detail batch.",
)

view = st.segmented_control(
    "Tampilan",
    options=["Kartu", "Tabel"],
    default="Kartu",
    key="batch_view_mode",
)

if not filtered:
    if batches:
        note("Tidak ada batch yang sesuai dengan filter saat ini.", kind="info")
    else:
        empty_state(
            "Belum ada batch",
            "Buat batch pertama untuk mulai membangun riwayat kopi yang transparan.",
        )
        if st.button(
            "Tambah batch pertama",
            icon=":material/add_circle:",
            type="primary",
            width="stretch",
        ):
            st.switch_page("app_pages/tambah_batch.py")
elif view == "Tabel":
    rows = []
    for batch in filtered:
        rows.append(
            {
                "Token ID": int(batch["token_id"]),
                "Nama Kopi": batch["coffee_name"],
                "Asal": batch["origin"],
                "Jumlah": f"{format_number(batch['quantity'])} kg",
                "Status": [STATUS_LABELS[batch["status"]]],
                "Pemilik": format_address(batch.get("owner", ""), 5),
                "Dibuat": format_short_timestamp(batch["created_at"]),
            }
        )

    dataframe = pd.DataFrame(rows)
    event = st.dataframe(
        dataframe,
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "Token ID": st.column_config.NumberColumn("Token ID", width="small"),
            "Nama Kopi": st.column_config.TextColumn("Nama Kopi", width="medium"),
            "Asal": st.column_config.TextColumn("Asal", width="medium"),
            "Jumlah": st.column_config.TextColumn("Jumlah", width="small"),
            "Status": st.column_config.MultiselectColumn(
                "Status",
                options=[STATUS_LABELS[code] for code in STATUS_ORDER],
                color=[
                    STATUS_COLORS[
                        {
                            0: "CREATED",
                            1: "HARVESTED",
                            2: "PROCESSED",
                            3: "IN_TRANSIT",
                            4: "WAREHOUSED",
                            5: "RETAIL",
                            6: "SOLD",
                        }[code]
                    ]
                    for code in STATUS_ORDER
                ],
                disabled=True,
            ),
            "Pemilik": st.column_config.TextColumn("Pemilik", width="small"),
            "Dibuat": st.column_config.TextColumn("Dibuat", width="small"),
        },
        key="batch_table",
    )

    selected_rows = getattr(getattr(event, "selection", None), "rows", [])
    if selected_rows:
        row_index = selected_rows[0]
        open_token(int(dataframe.iloc[row_index]["Token ID"]))
else:
    for start in range(0, len(filtered), 2):
        columns = st.columns(2, gap="medium")
        for column, batch in zip(columns, filtered[start:start + 2]):
            with column:
                batch_card(batch)
                if st.button(
                    "Buka detail",
                    key=f"open_batch_{batch['token_id']}",
                    icon=":material/arrow_forward:",
                    width="stretch",
                ):
                    open_token(batch["token_id"])
