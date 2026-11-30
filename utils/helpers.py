from datetime import datetime, timedelta, timezone
from html import escape
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from web3 import Web3

try:
    LOCAL_TZ = ZoneInfo("Asia/Jakarta")
    LOCAL_TZ_LABEL = "WIB"
except ZoneInfoNotFoundError:
    LOCAL_TZ = timezone(timedelta(hours=7))
    LOCAL_TZ_LABEL = "WIB"

MONTHS_ID = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agu",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}


def escape_text(value) -> str:
    return escape(str(value or ""), quote=True)


def _local_datetime(timestamp: int) -> datetime:
    return datetime.fromtimestamp(int(timestamp), tz=LOCAL_TZ)


def format_timestamp(timestamp: int) -> str:
    try:
        value = _local_datetime(timestamp)
        return (
            f"{value.day:02d} {MONTHS_ID[value.month]} {value.year} · "
            f"{value:%H:%M} {LOCAL_TZ_LABEL}"
        )
    except (ValueError, TypeError, OSError):
        return "Waktu tidak valid"


def format_short_timestamp(timestamp: int) -> str:
    try:
        value = _local_datetime(timestamp)
        return f"{value.day:02d} {MONTHS_ID[value.month]} {value.year}"
    except (ValueError, TypeError, OSError):
        return "Tanggal tidak valid"


def format_iso_timestamp(timestamp: int) -> str:
    try:
        return datetime.fromtimestamp(
            int(timestamp),
            tz=timezone.utc,
        ).isoformat()
    except (ValueError, TypeError, OSError):
        return ""


def format_relative_time(timestamp: int) -> str:
    try:
        value = _local_datetime(timestamp)
        now = datetime.now(LOCAL_TZ)
        seconds = int((now - value).total_seconds())

        if seconds < 45:
            return "baru saja"
        if seconds < 3600:
            minutes = max(1, seconds // 60)
            return f"{minutes} menit lalu"
        if seconds < 86400:
            hours = max(1, seconds // 3600)
            return f"{hours} jam lalu"
        if seconds < 604800:
            days = max(1, seconds // 86400)
            return f"{days} hari lalu"
        return format_short_timestamp(timestamp)
    except (ValueError, TypeError, OSError):
        return "Waktu tidak valid"


def format_address(address: str, length: int = 6) -> str:
    if not address:
        return ""
    address = str(address)
    if len(address) <= length * 2 + 2:
        return address
    return f"{address[:length + 2]}…{address[-length:]}"


def format_hash(tx_hash: str, length: int = 8) -> str:
    if not tx_hash:
        return ""
    tx_hash = str(tx_hash)
    if len(tx_hash) <= length * 2 + 2:
        return tx_hash
    return f"{tx_hash[:length + 2]}…{tx_hash[-length:]}"


def format_eth_balance(balance_wei: int, decimals: int = 4) -> str:
    return f"{Web3.from_wei(balance_wei, 'ether'):.{decimals}f} ETH"


def format_gas_price(gas_price_wei: int) -> str:
    return f"{Web3.from_wei(gas_price_wei, 'gwei'):.2f} Gwei"


def format_quantity(value: int) -> str:
    return f"{int(value):,}".replace(",", ".")


def format_number(value: int) -> str:
    """Format integer with Indonesian thousand separator (dot)."""
    return format_quantity(value)


def validate_address(address: str) -> bool:
    return Web3.is_address(address) if address else False


def validate_required_fields(
    data: dict,
    required: list[str],
) -> tuple[bool, list[str]]:
    missing = [field for field in required if not data.get(field)]
    return len(missing) == 0, missing


def truncate_string(text: str, max_length: int = 50) -> str:
    if len(text) <= max_length:
        return text
    return text[: max_length - 1] + "…"


def safe_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def humanize_action(action: str) -> str:
    if not action:
        return "Aktivitas"
    return str(action).replace("_", " ").strip().title()


def zero_address(address: str) -> bool:
    return not address or address.lower() == "0x" + "0" * 40
