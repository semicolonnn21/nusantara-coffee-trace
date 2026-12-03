# Nusantara Coffee Trace

Aplikasi traceability kopi berbasis blockchain (Hardhat + Streamlit) dengan UI premium "Nusantara Coffee Trace".

## Fitur Utama

- **Mint NFT Batch Kopi**: Catat batch baru dengan nama, asal, jumlah, metadata URI.
- **Perjalanan Status On-Chain**: CREATED → HARVESTED → PROCESSED → IN_TRANSIT → WAREHOUSED → RETAIL → SOLD.
- **Alur Pengiriman Dua Pihak**: Pengirim memulai `shipCoffee`, penerima konfirmasi `receiveCoffee` (custody berpindah otomatis).
- **Transfer Custody**: Alihkan kepemilikan NFT (kecuali status PROCESSED/IN_TRANSIT).
- **Riwayat Lengkap**: Event log (BatchCreated, StatusUpdated, CoffeeShipped, CoffeeReceived, CustodyTransferred, Transfer) dengan filter & ekspor CSV.
- **Integrasi MetaMask**: Transaksi dikonfirmasi via MetaMask (Hardhat Local chain 31337).
- **UI Premium**: Design system kopi (light/dark native), hero, KPI, stepper, timeline, card, badge, empty state.

## Persyaratan

- Node.js 18+ (untuk Hardhat)
- Python 3.10+ (venv `blockchain` sudah disiapkan)
- MetaMask browser extension

## Quick Start

```bash
# 1. Install dependencies (Node)
npm ci

# 2. Compile & deploy kontrak
npx hardhat compile
npx hardhat node          # terminal 1: jalankan node lokal (chain 31337)
npx hardhat run scripts/deploy.js --network localhost  # terminal 2

# 3. Seed data demo (opsional, terminal 2)
./blockchain/bin/python scripts/seed_demo.py

# 4. Jalankan aplikasi Streamlit
./blockchain/bin/python -m streamlit run app.py
```

Aplikasi akan terbuka di `http://localhost:8501`.

## Konfigurasi MetaMask

1. Buka MetaMask → Add Network:
   - Network Name: `Hardhat Local`
   - RPC URL: `http://127.0.0.1:8545`
   - Chain ID: `31337`
   - Currency Symbol: `ETH`
2. Import akun Hardhat #0 (private key: `0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80`) untuk mint batch sebagai creator.
3. Import akun #1 dan #2 untuk receiver warehouse & retail.

## Konfigurasi Auth Community Cloud

Auth memakai token sesi bertanda tangan yang disimpan pada `sessionStorage` tab
browser. Perpindahan halaman dan reload pada tab yang sama tidak meminta login
ulang; tab baru tetap meminta signature MetaMask ulang. Status akun dan
persetujuan admin disimpan di Supabase agar tidak hilang saat Community Cloud
me-restart aplikasi.

1. Buat project Supabase dan jalankan SQL di `docs/supabase/auth_users.sql`.
2. Tambahkan secrets berikut pada Streamlit Community Cloud:

```toml
SUPABASE_URL = "https://your-project.supabase.co"
SUPABASE_SERVICE_ROLE_KEY = "your-server-side-supabase-key"
AUTH_SESSION_SECRET = "long-random-server-side-session-secret"
INITIAL_ADMIN_WALLET = "0x..."
```

`SUPABASE_SERVICE_ROLE_KEY` diperlukan karena aplikasi server Streamlit perlu
membaca dan memperbarui `auth_users` yang dilindungi Row Level Security. Jika
Anda tetap memakai nama secret lama `SUPABASE_KEY`, nilainya harus berupa
service-role/server-side key, bukan anon atau publishable key. Jangan pernah
menaruh service-role key di kode browser atau frontend.

`AUTH_SESSION_SECRET` wajib diisi dengan nilai acak panjang dan hanya digunakan
di server. Aplikasi menggunakannya untuk menandatangani sesi login pada tab
browser; signature MetaMask dan private key tidak disimpan.

3. Jangan commit nilai secrets atau private key ke repository.
4. Admin awal otomatis dibuat sebagai akun `Admin` approved saat registry pertama
   kali dibuka. Form register publik tidak menyediakan role `Admin`.

## Konfigurasi Blockchain Community Cloud

Untuk deployment Streamlit Community Cloud, aplikasi membaca konfigurasi
production dari Streamlit Secrets dan terhubung ke Sepolia (chain ID
`11155111`). ABI yang digunakan adalah file yang di-commit di
`contracts/CoffeeTraceability.json`; folder Hardhat `artifacts/` tidak diperlukan
oleh aplikasi production.

Tambahkan secrets berikut:

```toml
SEPOLIA_RPC_URL = "https://sepolia..."
CONTRACT_ADDRESS = "0x..."
```

`CONTRACT_ADDRESS` harus merupakan address kontrak `CoffeeTraceability` yang
benar-benar sudah di-deploy ke Sepolia. Aplikasi akan menolak RPC yang
terhubung ke chain selain `11155111` atau address kontrak yang tidak valid.

Pembacaan event on-chain dipotong menjadi rentang kecil. Nilai
`ETH_GETLOGS_CHUNK_SIZE` harus mengikuti batas provider: Alchemy free tier hanya
mengizinkan 10 blok per `eth_getLogs`, sedangkan publicnode mengizinkan rentang
lebih besar. Aplikasi mencari blok deploy secara otomatis; `DEPLOY_BLOCK` bisa
ditambahkan untuk melewati pencarian tersebut.

Konfigurasi yang disarankan agar pembacaan tidak menghabiskan kuota Alchemy:

```toml
SEPOLIA_RPC_URL = "https://ethereum-sepolia-rpc.publicnode.com"
CONTRACT_ADDRESS = "0x..."
ETH_GETLOGS_CHUNK_SIZE = "1000"
DEPLOY_BLOCK = "12243616"
ARCHIVE_RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/..."
ARCHIVE_GETLOGS_CHUNK_SIZE = "10"
```

`ARCHIVE_RPC_URL` bersifat opsional tetapi disarankan. publicnode mem-prune
log lebih tua dari sekitar 10.000 blok, sehingga `eth_getLogs` dari blok deploy
dapat ditolak dengan error `4444 pruned history unavailable`. Saat itu terjadi,
aplikasi mengulang rentang yang sama ke `ARCHIVE_RPC_URL` dan memotongnya
menjadi `ARCHIVE_GETLOGS_CHUNK_SIZE` blok per request (default 10, mengikuti
batas Alchemy free tier). Endpoint arsip harus berada pada chain `11155111`;
chain lain ditolak. Tanpa `ARCHIVE_RPC_URL`, error 4444 tetap ditampilkan.

Endpoint aplikasi bersifat read-only; transaksi tetap dikonfirmasi melalui
MetaMask pada network Sepolia. Fallback hanya berlaku untuk pembacaan event yang
terkena pruned history — bukan failover umum. Jika publicnode gangguan untuk
pembacaan lain, aplikasi ikut gangguan sampai endpoint diperbaiki atau diganti.

Streamlit tidak memerlukan `DEPLOYER_PRIVATE_KEY` atau `PRIVATE_KEY`. Transaksi
operasional dibuat untuk dikonfirmasi oleh MetaMask pengguna. Private key hanya
digunakan secara lokal oleh script deploy/seed dan tidak boleh masuk repository
atau Streamlit Secrets.

Saat development lokal, jika kedua secret production tersebut tidak tersedia,
aplikasi tetap menggunakan `RPC_URL` dari `.env` dan address dari
`deployment.json`.

Untuk development tanpa Supabase, gunakan `AuthRegistry(memory=True,
initial_admin="0x...")` pada test atau skrip lokal. Backend file lokal bukan
pilihan persistence untuk deployment Community Cloud.

## Struktur Project

```
├── app.py                     # Entry point & navigation
├── app_pages/                 # 7 halaman (Dashboard, Daftar Batch, Tambah Batch, Detail Kopi, Update Status, Pengiriman, Transaksi)
├── components/
│   ├── wallet.py              # CCv2 MetaMask panel (connect, chain switch, sign)
│   └── forms.py               # Form create/update/ship/receive/transfer
├── config/
│   ├── constants.py           # Brand, status, event, warna, ABI paths
│   └── settings.py            # st.set_page_config
├── services/
│   ├── blockchain.py          # Web3 connection, contract loading, .env
│   ├── batch_service.py       # Read contract: batch, history, events, stats
│   └── wallet_service.py      # Build tx data, request_id, pending action
├── ui/
│   ├── styles.css             # Design system (CSS variables, hero, KPI, card, stepper, timeline)
│   ├── icons.py               # Inline SVG icons (Material-like)
│   ├── components.py          # Reusable UI: hero, kpi_card, status_badge, stepper, timeline, batch_card, empty_state
│   ├── feedback.py            # Flash, friendly error, process pending tx, receipt card
│   ├── page_utils.py          # Page header, service loader, token resolver
│   └── transactions.py        # Queue/confirm wallet tx, cancel pending
├── utils/
│   ├── helpers.py             # Format timestamp WIB, address, hash, escape, relative time
│   └── state.py               # SessionState (pending_action, flash, wallet, token)
├── scripts/
│   ├── deploy.js              # Hardhat deploy (saves deployment.json + blockNumber)
│   └── seed_demo.py           # Seed 7 batch covering all statuses + custody transfer
├── contracts/
│   └── CoffeeTraceability.sol # ERC721 + status flow + 2-party shipping + custody transfer
├── assets/                    # SVG: logo, logo-mark, favicon, hero-coffee, empty-batch
├── deployment.json            # Contract address, chainId, blockNumber
├── .env                       # RPC_URL, PRIVATE_KEY (optional)
└── .streamlit/config.toml     # Theme, fonts, radius, palette, sidebar
```

## Halaman & Alur

| Halaman | Fungsi |
|---------|--------|
| **Dashboard** | Hero, 4 KPI, chart distribusi status, aktivitas terbaru, wallet panel, quick actions |
| **Daftar Batch** | Search, filter status, sort, toggle kartu/tabel, buka detail |
| **Tambah Batch** | Form create + review, wallet panel mint NFT, redirect ke Detail |
| **Detail Kopi** | Summary card, stepper perjalanan, custody & aksi (update, ship, receive, transfer), timeline riwayat |
| **Update Status** | Pilih transisi valid (owner only), wallet confirm |
| **Pengiriman** | Tab Kirim (owner, status PROCESSED) & Terima (receiver, status IN_TRANSIT) |
| **Transaksi** | Filter event/token/blok, tabel berwarna, ekspor CSV |

## Design System

- **Brand**: Nusantara Coffee Trace · "From Origin to Every Cup."
- **Warna**: Espresso `#2B1D16`, Coffee Brown `#5A3825`, Roasted Bean `#79513A`, Cream `#F7F3EA`, Warm White `#FFFEFA`, Sand `#E8DDCC`, Cocoa Gray `#8B8178`. Aksen: Forest Green `#315C43`, Leaf Green `#66865A`, Antique Gold `#C49A54`.
- **Semantik**: Success `#32805A`, Warning `#C58B36`, Danger `#B94B43`, Info `#477B9D`.
- **Font**: Plus Jakarta Sans (body, UI), Playfair Display (hero/editorial), JetBrains Mono (code) via Google Fonts.
- **Radius**: 4–24px (xs, sm, md, lg, xl, 2xl, full). Card default 16px, button 10px.
- **Icon**: Lucide Icons (outline, stroke 1.75–2px), satu-satunya library ikon.
- **Motion**: Dial 2 — Smooth (200ms default), ease-out, tanpa loop tak hingga.
- **Theme**: Native Streamlit light/dark (`.streamlit/config.toml`), CSS pakai `--color-*` tokens.
- **Ilustrasi**: SVG di `assets/` — hero-coffee, empty-batch, harvest, roast, ship, retail, sold, empty-wallet.

## Development

```bash
# Lint Python
./blockchain/bin/python -m compileall app.py app_pages components config services ui utils

# Test kontrak
npx hardhat test

# Reset database (Hardhat node restart + deploy ulang + seed)
```

## Catatan

- Private key `.env` hanya untuk fitur demo/seed. Transaksi produksi pakai MetaMask.
- `deployment.json` diperbarui otomatis saat deploy (termasuk `blockNumber` untuk optimasi log).
- `process_receipt` warning `MismatchedABI` pada seed adalah cosmetic; event tetap tercatat.
- CCv2 wallet component (`components/wallet.py`) mount sekali per halaman, handle pending action survives rerun.

## Lisensi

MIT
