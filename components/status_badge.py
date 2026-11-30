import streamlit as st

from config.constants import STATUS_COLORS, STATUS_NAMES, STATUS_ORDER


def render_status_badge(status: int, size: str = "normal") -> str:
    status_name = STATUS_NAMES.get(status, "UNKNOWN")
    color = STATUS_COLORS.get(status_name, STATUS_COLORS["UNKNOWN"])

    size_styles = {
        "small": "font-size: 0.7rem; padding: 0.15rem 0.5rem;",
        "normal": "font-size: 0.75rem; padding: 0.25rem 0.75rem;",
        "large": "font-size: 0.875rem; padding: 0.375rem 1rem;",
    }

    style = size_styles.get(size, size_styles["normal"])

    return f"""
    <span class="coffee-status" style="{style} background-color: {color}20; color: {color}; border: 1px solid {color};">
        {status_name}
    </span>
    """


def render_status_indicator(status: int, label: str = "") -> str:
    status_name = STATUS_NAMES.get(status, "UNKNOWN")
    color = STATUS_COLORS.get(status_name, STATUS_COLORS["UNKNOWN"])

    indicator = f"""
        <div style="display: flex; align-items: center; gap: 0.5rem;">
            <div style="width: 12px; height: 12px; border-radius: 50%; background-color: {color};"></div>
            <span style="font-weight: 500;">{status_name}</span>
        </div>
        """

    if label:
        indicator = f"""
        <div style="display: flex; align-items: center; gap: 1rem;">
            <span style="color: var(--color-text-primary); opacity: 0.7;">{label}:</span>
            {indicator}
        </div>
        """

    return indicator


def render_status_progress(current_status: int):
    try:
        current_index = STATUS_ORDER.index(STATUS_NAMES.get(current_status, "CREATED"))
    except ValueError:
        current_index = 0

    steps_html = '<div style="display: flex; align-items: center; gap: 0.5rem;">'

    for i, step in enumerate(STATUS_ORDER):
        color = STATUS_COLORS.get(step, STATUS_COLORS["UNKNOWN"])

        if i < current_index:
            step_color = color
            completed = True
        elif i == current_index:
            step_color = color
            completed = False
        else:
            step_color = "#8B8178"
            completed = False

        connector = ""
        if i < len(STATUS_ORDER) - 1:
            connector = f'<div style="flex: 1; height: 2px; background-color: {"#315C43" if i < current_index else "#E8DDCC"};"></div>'

        steps_html += f"""
        <div style="display: flex; flex-direction: column; align-items: center; flex: 1; position: relative;">
            <div style="
                width: 24px; height: 24px; border-radius: 50%;
                background-color: {step_color};
                border: 3px solid {step_color if completed else 'var(--color-white)'};
                display: flex; align-items: center; justify-content: center;
                color: white; font-size: 0.7rem; font-weight: bold;
                z-index: 1;
            ">
                {'✓' if completed else str(i + 1)}
            </div>
            <div style="font-size: 0.65rem; text-align: center; margin-top: 0.25rem; color: var(--color-text-primary); opacity: {1 if i <= current_index else 0.4};">
                {step}
            </div>
            {connector}
        </div>
        """

    steps_html += '</div>'

    return steps_html


def render_status_selectbox(
    label: str,
    current_status: int,
    key: str,
    allowed_transitions: list[int] | None = None,
) -> int | None:
    status_name = STATUS_NAMES.get(current_status, "CREATED")

    if allowed_transitions:
        options = {
            STATUS_NAMES[s]: s
            for s in allowed_transitions
            if s in STATUS_NAMES
        }
    else:
        current_index = STATUS_ORDER.index(status_name) if status_name in STATUS_ORDER else 0
        next_statuses = [
            s for s in STATUS_NAMES.values()
            if STATUS_ORDER.index(s) > current_index
        ]
        options = {name: code for code, name in STATUS_NAMES.items() if name in next_statuses}

    if not options:
        st.info("Tidak ada transisi status yang valid.")
        return None

    selected = st.selectbox(
        label,
        options=list(options.keys()),
        key=key,
    )

    return options[selected]