from pathlib import Path

PROJECT_DIR = Path(__file__).parent.parent
ASSETS_DIR = PROJECT_DIR / "assets"
UI_DIR = PROJECT_DIR / "ui"

APP_NAME = "Nusantara Coffee Trace"
APP_TAGLINE = "Dari kebun ke cangkir, setiap langkah tercatat."
APP_VERSION = "1.0.0"

DEFAULT_RPC_URL = "http://127.0.0.1:8545"
DEPLOYMENT_PATH = PROJECT_DIR / "deployment.json"
ARTIFACT_PATH = (
    PROJECT_DIR
    / "artifacts"
    / "contracts"
    / "CoffeeTraceability.sol"
    / "CoffeeTraceability.json"
)

ZERO_ADDRESS = "0x0000000000000000000000000000000000000000"

STATUS_NAMES = {
    0: "CREATED",
    1: "HARVESTED",
    2: "PROCESSED",
    3: "IN_TRANSIT",
    4: "WAREHOUSED",
    5: "RETAIL",
    6: "SOLD",
}

STATUS_LABELS = {
    0: "Dibuat",
    1: "Dipanen",
    2: "Diproses",
    3: "Dalam Pengiriman",
    4: "Di Warehouse",
    5: "Siap Retail",
    6: "Terjual",
}

STATUS_DESCRIPTIONS = {
    0: "Batch telah dicatat dan di-mint sebagai NFT.",
    1: "Hasil panen telah diverifikasi dan dicatat.",
    2: "Batch selesai diproses dan siap dikirim.",
    3: "Batch sedang menuju penerima yang telah ditentukan.",
    4: "Penerima telah mengonfirmasi penerimaan batch.",
    5: "Batch tersedia pada jalur distribusi retail.",
    6: "Batch telah terjual kepada konsumen.",
}

STATUS_COLORS = {
    "CREATED": "#8B8178",
    "HARVESTED": "#315C43",
    "PROCESSED": "#477B9D",
    "IN_TRANSIT": "#D97706",
    "WAREHOUSED": "#79513A",
    "RETAIL": "#66865A",
    "SOLD": "#315C43",
    "UNKNOWN": "#8B8178",
}

STATUS_ICONS = {
    0: "Plus",
    1: "Sprout",
    2: "Factory",
    3: "Truck",
    4: "Warehouse",
    5: "Store",
    6: "Check",
}

STATUS_ORDER = [0, 1, 2, 3, 4, 5, 6]
STATUS_SEQUENCE = [STATUS_NAMES[code] for code in STATUS_ORDER]

STATUS_TRANSITIONS = {
    0: [1],
    1: [2],
    2: [3],
    3: [4],
    4: [5],
    5: [6],
    6: [],
}

UPDATE_STATUS_TRANSITIONS = {
    0: [1],
    1: [2],
    2: [],
    3: [],
    4: [5],
    5: [6],
    6: [],
}

STATUS_OPTIONS = {
    STATUS_LABELS[code]: code
    for code in STATUS_ORDER
}

STATUS_META = {
    code: {
        "code": code,
        "name": STATUS_NAMES[code],
        "label": STATUS_LABELS[code],
        "description": STATUS_DESCRIPTIONS[code],
        "color": STATUS_COLORS[STATUS_NAMES[code]],
        "icon": STATUS_ICONS[code],
    }
    for code in STATUS_ORDER
}

EVENT_NAMES = [
    "BatchCreated",
    "StatusUpdated",
    "CoffeeShipped",
    "CoffeeReceived",
    "CustodyTransferred",
    "Transfer",
]

EVENT_META = {
    "BatchCreated": {
        "label": "Batch dibuat",
        "icon": "Plus",
        "color": "#315C43",
    },
    "StatusUpdated": {
        "label": "Status diperbarui",
        "icon": "RefreshCw",
        "color": "#66865A",
    },
    "CoffeeShipped": {
        "label": "Pengiriman dimulai",
        "icon": "Truck",
        "color": "#C58B36",
    },
    "CoffeeReceived": {
        "label": "Penerimaan dikonfirmasi",
        "icon": "Warehouse",
        "color": "#79513A",
    },
    "CustodyTransferred": {
        "label": "Custody dialihkan",
        "icon": "GitBranch",
        "color": "#477B9D",
    },
    "Transfer": {
        "label": "NFT berpindah",
        "icon": "Link",
        "color": "#8B8178",
    },
}

EVENT_LABELS = {
    event_name: meta["label"]
    for event_name, meta in EVENT_META.items()
}

ACTION_META = {
    "BATCH_CREATED": {
        "label": "Batch dibuat",
        "icon": "Plus",
        "color": "#315C43",
    },
    "HARVESTED": {
        "label": "Panen dicatat",
        "icon": "Sprout",
        "color": "#315C43",
    },
    "PROCESSED": {
        "label": "Proses selesai",
        "icon": "Factory",
        "color": "#477B9D",
    },
    "IN_TRANSIT": {
        "label": "Dalam pengiriman",
        "icon": "Truck",
        "color": "#D97706",
    },
    "WAREHOUSED": {
        "label": "Diterima di warehouse",
        "icon": "Warehouse",
        "color": "#79513A",
    },
    "RETAIL": {
        "label": "Masuk jalur retail",
        "icon": "Store",
        "color": "#66865A",
    },
    "SOLD": {
        "label": "Terjual",
        "icon": "Check",
        "color": "#315C43",
    },
    "SHIPMENT_CONFIRMED_BY_SENDER": {
        "label": "Pengiriman dikonfirmasi pengirim",
        "icon": "Truck",
        "color": "#C58B36",
    },
    "WAREHOUSE_RECEIPT_CONFIRMED_BY_RECEIVER": {
        "label": "Penerimaan dikonfirmasi penerima",
        "icon": "Warehouse",
        "color": "#79513A",
    },
    "CUSTODY_TRANSFERRED": {
        "label": "Custody dialihkan",
        "icon": "GitBranch",
        "color": "#477B9D",
    },
}

GAS_LIMIT = 800000
PRIORITY_FEE_GWEI = 1

DARK_THEME_COLORS = {
    "--color-espresso": "#F7F3EA",
    "--color-coffee": "#E8DDCC",
    "--color-roasted": "#C49A54",
    "--color-cream": "#2B1D16",
    "--color-white": "#1F1712",
    "--color-sand": "#5A3825",
    "--color-forest": "#66865A",
    "--color-leaf": "#8B8178",
    "--color-gold": "#C49A54",
    "--color-text-primary": "#F7F3EA",
    "--color-text-secondary": "#C49A54",
    "--color-success": "#4CAF7A",
    "--color-warning": "#E0A458",
    "--color-danger": "#D46A6A",
    "--color-info": "#6FA8D6",
}
