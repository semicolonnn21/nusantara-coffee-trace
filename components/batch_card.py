import streamlit as st

from config.constants import STATUS_COLORS, STATUS_NAMES


def render_status_badge(status: int) -> str:
    status_name = STATUS_NAMES.get(status, "UNKNOWN")
    color = STATUS_COLORS.get(status_name, STATUS_COLORS["UNKNOWN"])

    return f"""
    <span class="coffee-status coffee-badge" style="background-color: {color}20; color: {color}; border: 1px solid {color};">
        {status_name}
    </span>
    """


def render_batch_card(batch: dict, show_owner: bool = True, clickable: bool = False, key_prefix: str = ""):
    status_name = STATUS_NAMES.get(batch["status"], "UNKNOWN")
    color = STATUS_COLORS.get(status_name, STATUS_COLORS["UNKNOWN"])

    badge_html = f"""
    <span class="coffee-status coffee-badge" style="background-color: {color}20; color: {color}; border: 1px solid {color};">
        {status_name}
    </span>
    """

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Token ID", batch["token_id"])

    with col2:
        st.metric("Jumlah", f"{batch['quantity']} kg")

    with col3:
        st.markdown(badge_html, unsafe_allow_html=True)

    with col4:
        from utils.helpers import format_timestamp
        st.metric("Dibuat", format_timestamp(batch["created_at"]).split(" ")[0])

    st.write(f"**Nama kopi:** {batch['coffee_name']}")
    st.write(f"**Asal:** {batch['origin']}")

    if show_owner and "owner" in batch:
        st.write(f"**Pemilik:** `{batch['owner']}`")

    if clickable:
        if st.button("Lihat detail", key=f"{key_prefix}_detail_{batch['token_id']}", use_container_width=True):
            st.session_state["selected_token_id"] = batch["token_id"]
            st.switch_page("app_pages/detail_kopi.py")


def render_batch_table(batches: list[dict], key_prefix: str = ""):
    if not batches:
        st.info("Belum ada batch yang cocok dengan filter ini.")
        return

    for batch in batches:
        with st.container():
            st.markdown('<div class="batch-card">', unsafe_allow_html=True)
            render_batch_card(batch, key_prefix=key_prefix)
            st.markdown('</div>', unsafe_allow_html=True)


def render_batch_selectbox(batches: list[dict], label: str, key: str, format_func=None):
    if not batches:
        st.selectbox(label, options=[], key=key)
        return None

    if format_func is None:
        format_func = lambda b: f"#{b['token_id']} - {b['coffee_name']} ({STATUS_NAMES.get(b['status'], 'UNKNOWN')})"

    options = {format_func(b): b["token_id"] for b in batches}
    selected_label = st.selectbox(label, options=list(options.keys()), key=key)
    return options.get(selected_label)


def render_compact_batch_info(batch: dict):
    status_name = STATUS_NAMES.get(batch["status"], "UNKNOWN")
    color = STATUS_COLORS.get(status_name, STATUS_COLORS["UNKNOWN"])

    st.markdown(f"""
    <div style="display: flex; align-items: center; gap: 1rem; padding: 0.5rem;">
        <strong>#{batch['token_id']}</strong>
        <span>{batch['coffee_name']}</span>
        <span style="color: #8B8178;">|</span>
        <span>{batch['origin']}</span>
        <span style="color: #8B8178;">|</span>
        <span>{batch['quantity']} kg</span>
        <span style="color: #8B8178;">|</span>
        <span class="coffee-status coffee-badge" style="background-color: {color}20; color: {color}; border: 1px solid {color};">
            {status_name}
        </span>
    </div>
    """, unsafe_allow_html=True)