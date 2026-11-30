# Streamlit UI Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membuat seluruh halaman Streamlit lebih elegan dan mudah dipindai tanpa mengubah alur blockchain.

**Architecture:** Pertahankan data/service dan komponen Streamlit yang ada. Perbaiki aturan CSS global yang menyebabkan nested card, lalu tata ulang visual dashboard melalui komponen reusable dan grid Streamlit; biarkan halaman lain mewarisi token dan surface yang lebih konsisten.

**Tech Stack:** Python 3.10+, Streamlit, Altair, CSS.

**Spec:** `docs/superpowers/specs/2026-11-30-dashboard-ui-redesign-design.md`

## Global Constraints

- Framework tetap Streamlit; tidak menambah dependency frontend atau framework baru.
- Tidak mengubah smart contract, service blockchain, API internal, state MetaMask, navigasi, dan alur transaksi.
- CSS utama tetap di `ui/styles.css`, komponen reusable tetap di `ui/components.py`.
- Bahasa UI tetap Bahasa Indonesia; gunakan data yang sudah tersedia.
- Tampilan harus tetap usable tanpa data dan ketika node blockchain offline.

## File Map

- `ui/styles.css`: token visual, surface global, layout dashboard, responsivitas, dan focus/motion.
- `ui/components.py`: penyesuaian markup hero/KPI/aktivitas jika diperlukan untuk hierarki visual; tidak menyentuh data atau aksi.
- `app_pages/dashboard.py`: komposisi hero, KPI, chart, wallet, jaringan, aktivitas, dan quick actions.
- `app_pages/daftar_batch.py`, `app_pages/transaksi.py`: filter dengan label terlihat dan ritme tabel/list yang konsisten.
- `app_pages/tambah_batch.py`, `app_pages/shipping.py`, `app_pages/update_status.py`, `app_pages/detail_kopi.py`: komposisi form, ringkasan status, dan ilustrasi yang proporsional.
- `tests/test_dashboard_ui.py`: pengujian kontrak statis markup/CSS agar selector tidak kembali terlalu luas, dan bagian dashboard tetap tersedia.
- `docs/superpowers/specs/2026-11-30-dashboard-ui-redesign-design.md`: dokumen desain yang disetujui.

## Review Focus

- Nested `st.container(border=True)` dan child widgets tidak mendapat border/padding ganda: uji selector CSS Task 1.
- Warna status, tombol, alert, dan widget di panel tidak ditimpa `!important` menyeluruh: uji selector CSS Task 1.
- Statistik kosong menampilkan pesan empty chart dan ajakan membuat batch: uji source/dashboard Task 2.
- Aktivitas panjang dan lebar mobile tidak memaksa halaman overflow: uji aturan CSS mobile Task 2.
- Network offline tetap menampilkan fallback existing, bukan panel kosong: uji bahwa error handler/dashboard masih ada Task 2.

---

### Task 1: Surface dan token global yang konsisten

**Files:**
- Modify: `ui/styles.css:1-135, 980-1048, 1256-1309`
- Create: `tests/test_dashboard_ui.py`

**Interfaces:**
- Consumes: `.streamlit/config.toml` light/dark theme dan `st.container(border=True)`.
- Produces: selector terbatas untuk bordered container; visual tokens shared untuk Task 2.

- [ ] **Step 1: Tulis tes statis yang gagal** untuk memastikan CSS tidak memuat selector `div[data-testid="stContainer"] > div` yang memberi card pada child, dan tidak memuat `div[data-testid="stContainer"] *` yang memaksa warna semua teks. Tambahkan pengecekan focus-visible dan reduced-motion tetap ada.
- [ ] **Step 2: Jalankan** `./blockchain/bin/python -m unittest discover -s tests -v`; ekspektasi: gagal karena dua selector masih ada.
- [ ] **Step 3: Perbaiki `ui/styles.css`**: scope surface ke bordered container saja, hilangkan child border/forced text; rapikan spacing, typography, navigasi sidebar, button, form, tab, data surface, dan warna light/dark menggunakan existing tokens. Jangan hapus state focus/reduced-motion.
- [ ] **Step 4: Jalankan tes yang sama**; ekspektasi: lulus.

### Task 2: Dashboard-first composition dan mobile reflow

**Files:**
- Modify: `app_pages/dashboard.py:31-212`
- Modify: `ui/components.py:53-120, 281-305` (hanya bila markup perlu atribut baru)
- Modify: `ui/styles.css:136-389, 576-628, 1180-1244`
- Modify: `tests/test_dashboard_ui.py`

**Interfaces:**
- Consumes: `hero`, `kpi_card`, `activity_list`, `note`, `empty_state`, `render_wallet`, `service.get_stats()`, `service.get_recent_activity()`, `network`.
- Produces: dashboard yang tetap menampilkan hero, empat KPI, distribusi status Altair, wallet, jaringan, aktivitas, dan tiga quick actions; komposisi responsif tanpa mengubah signature service.

- [ ] **Step 1: Tambah tes yang gagal** untuk keberadaan empat KPI, chart, wallet, jaringan, aktivitas, three quick actions, empty state, dan network error fallback; assert aturan mobile hero/KPI/activity dan `overflow-wrap` ada.
- [ ] **Step 2: Jalankan** `./blockchain/bin/python -m unittest discover -s tests -v`; ekspektasi: gagal karena aturan layout/markup baru belum ada.
- [ ] **Step 3: Komposisi ulang dashboard** menjadi header editorial singkat, empat KPI sejajar, panel analitik + status koneksi, aktivitas dan quick actions yang jelas. Pertahankan `st.altair_chart`, error handler, empty state, seluruh tombol `st.switch_page`, `st.rerun`, dan wallet.
- [ ] **Step 4: Perbarui CSS** agar hero lebih ringkas (ilustrasi tidak memaksa tinggi), KPI sejajar, surface panel tidak nested, aktivitas panjang wrap, dan layout 2/1 kolom sesuai viewport. Pastikan selector CSS menargetkan elemen yang benar-benar dirender oleh Streamlit.
- [ ] **Step 5: Jalankan** `./blockchain/bin/python -m unittest discover -s tests -v` dan `./blockchain/bin/python -m compileall -q app.py app_pages components config services ui utils tests`; ekspektasi: keduanya exit 0.

### Task 3: Verifikasi runtime dan review batas scope

**Files:**
- Modify: hanya file Task 1–2 jika verifikasi menemukan masalah UI.

**Interfaces:**
- Consumes: hasil Task 1–2.
- Produces: UI yang tervalidasi secara statis dan, bila node/browser tersedia, tervalidasi pada desktop dan mobile.

- [ ] **Step 1: Jalankan** `./blockchain/bin/python -m streamlit run app.py --server.headless true` dan cek health endpoint/server output; bila node blockchain offline, pastikan fallback jaringan tetap muncul tanpa exception Python.
- [ ] **Step 2: Jika browser testing tersedia**, inspeksi dashboard desktop dan mobile, sidebar, chart, wallet, empty/offline state; jika tidak tersedia, laporkan keterbatasan eksplisit tanpa mengklaim visual sudah tervalidasi.
- [ ] **Step 3: Jalankan ulang** unittest dan compileall; baca diff dan pastikan tidak ada file smart contract/service/wallet yang diubah dan tidak ada dependency baru.

### Task 3a: Penyelarasan enam halaman operasional dan penelusuran

**Files:**
- Modify: `app_pages/daftar_batch.py`, `app_pages/tambah_batch.py`, `app_pages/detail_kopi.py`, `app_pages/update_status.py`, `app_pages/shipping.py`, `app_pages/transaksi.py`
- Modify: `ui/styles.css`, `ui/components.py`, `ui/page_utils.py` jika perlu
- Modify: `tests/test_dashboard_ui.py`

- [ ] **Step 1: Tambah tes gagal** untuk struktur label filter, panel status, dan layout cards/metadata responsif.
- [ ] **Step 2: Jalankan unittest**; pastikan tes gagal pada kondisi lama.
- [ ] **Step 3: Tata halaman** dengan judul yang jelas, filter berlabel, panel dan ilustrasi berskala tepat, dan ringkasan batch yang reflow mobile; pertahankan semua callback dan izin transaksi.
- [ ] **Step 4: Jalankan unittest dan compileall**; ekspektasi exit 0.

## Note on Git

Workspace ini bukan git repository. Jangan melakukan `git init`, commit, atau mengubah riwayat tanpa permintaan pengguna. Gunakan verifikasi file/diff yang tersedia dan laporkan batasan ini di handoff.
