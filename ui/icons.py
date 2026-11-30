from functools import lru_cache
from pathlib import Path

from config.constants import ASSETS_DIR

_ICON_PATHS = {
    "Plus": '<path d="M12 5v14M5 12h14"/>',
    "Sprout": '<path d="M20 4c-8.5 0-15 4.5-15 11a5 5 0 0 0 5 5c6.5 0 10-6.5 10-16Z"/><path d="M4 21c2-5 6-9 12-12"/>',
    "Factory": '<path d="M12 3c1.8 3.2 5 4.4 5 8a5 5 0 0 1-10 0c0-2.1 1.2-3.5 2.5-4.5.5 1 1 1.8 2 2.3.2-2.2.7-4.3.5-5.8Z"/><path d="M8 21h8"/>',
    "Truck": '<path d="M3 7h11v9H3z"/><path d="M14 10h4l3 3v3h-7z"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    "Warehouse": '<path d="M3 21V9l9-5 9 5v12"/><path d="M7 21v-8h10v8"/><path d="M7 17h10"/>',
    "Store": '<path d="M4 10v10h16V10"/><path d="M3 4h18l-2 6H5L3 4Z"/><path d="M9 20v-6h6v6"/>',
    "Check": '<path d="m5 12 4 4L19 6"/>',
    "MapPin": '<path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
    "Coffee": '<path d="M4 8h13v5a6 6 0 0 1-6 6H10a6 6 0 0 1-6-6V8Z"/><path d="M17 9h2a3 3 0 0 1 0 6h-2"/><path d="M6 3v2M10 3v2M14 3v2"/><path d="M4 22h13"/>',
    "Network": '<circle cx="12" cy="12" r="2.5"/><circle cx="5" cy="5" r="2"/><circle cx="19" cy="5" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="m7 7 3 3M17 7l-3 3M7 17l3-3M17 17l-3-3"/>',
    "Wallet": '<path d="M4 6h14a2 2 0 0 1 2 2v10H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h12"/><path d="M16 12h4v4h-4a2 2 0 0 1 0-4Z"/>',
    "Alert": '<path d="M12 3 2.5 20h19L12 3Z"/><path d="M12 9v5M12 17.5v.5"/>',
    "Box": '<path d="m3 7 9-4 9 4-9 4-9-4Z"/><path d="M3 7v10l9 4 9-4V7"/><path d="M12 11v10"/>',
    "History": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/>',
    "Link": '<path d="M10 13a5 5 0 0 0 7.5.5l2-2a5 5 0 0 0-7-7l-1.2 1.2"/><path d="M14 11a5 5 0 0 0-7.5-.5l-2 2a5 5 0 0 0 7 7l1.2-1.2"/>',
    "LayoutDashboard": '<path d="M3 2h18v2H3zM3 7h18v10H3zM3 17h18v2H3zM7 22h10v2H7z"/>',
    "Package": '<path d="m21 10-7-3-7 3v9l7 3 7-3z"/><path d="M12 3v17"/><path d="m7 10 5 3 5-3z"/><path d="M7 13l5-3 5 3z"/>',
    "Blocks": '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>',
    "Gem": '<path d="m8 4 4 2 4-2"/><path d="M12 4v16l-4-2-4 2V4z"/><path d="m8 4 4 16 4-16"/>',
    "ArrowLeftRight": '<path d="M17 14l5-5-5-5M7 10l5 5-5 5M12 19h10M12 5h10"/>',
    "GitBranch": '<path d="M10 13v5"/><path d="M10 18c4.5 0 8-2.5 8-8v-4"/><path d="M16 13c2.5 0 4-1.5 4-4 0-2-1.2-3.7-3-4.3"/><circle cx="5" cy="13" r="2"/>',
    "ShieldCheck": '<path d="m12 3 8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6l8-3Z"/><path d="m8.5 12 2.3 2.3 4.7-5"/>',
    "QrCode": '<rect x="3" y="3" width="5" height="5"/><rect x="16" y="3" width="5" height="5"/><rect x="3" y="16" width="5" height="5"/><rect x="7" y="7" width="10" height="10" fill="none" stroke="currentColor" stroke-width="2"/><rect x="9" y="9" width="2" height="2"/><rect x="13" y="9" width="2" height="2"/><rect x="9" y="13" width="2" height="2"/><rect x="13" y="13" width="2" height="2"/>',
    "RefreshCw": '<path d="M1 4v4h4M20 20v-4h-4M4.93 4.93l10.14 10.14M19.07 19.07L8.93 8.93"/>',
    "Search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    "Settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-0.9a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1h-3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h0.9a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33h3a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v0.9a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82 1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-0.9a1.65 1.65 0 0 0-1.51 1z"/>',
    "UserRound": '<path d="M2 21a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2z"/><circle cx="18" cy="8" r="5"/><path d="M22 21a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2z"/>',
}


def icon(name: str, size: int = 20, class_name: str = "") -> str:
    paths = _ICON_PATHS.get(name, _ICON_PATHS["Alert"])
    classes = f"coffee-icon {class_name}".strip()
    return (
        f'<svg class="{classes}" width="{size}" height="{size}" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{paths}</svg>'
    )


@lru_cache(maxsize=16)
def illustration(name: str) -> str:
    path = ASSETS_DIR / name
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")
