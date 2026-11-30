# Streamlit UI Refresh Design

## Intent

Membuat Nusantara Coffee Trace terasa lebih elegan, terarah, dan mudah dipindai
untuk pekerjaan operasional sehari-hari. Dashboard menjadi pusat orientasi
pengguna: status jaringan dan wallet mudah ditemukan, metrik utama terbaca
cepat, distribusi status membantu pemantauan, dan aktivitas terbaru tetap dekat
dengan tindakan berikutnya.

## Goals

- Memperkuat hierarki visual di ketujuh halaman tanpa mengubah fitur bisnis.
- Memadatkan hero agar konten operasional muncul lebih awal.
- Menyatukan tampilan komponen native Streamlit dengan komponen HTML custom.
- Mempertahankan identitas kopi Nusantara: editorial, hangat, premium, dan
  informatif.
- Memperbaiki reflow desktop, tablet, dan mobile.
- Menjaga akses keyboard, focus state, kontras, dan state disabled/loading.

## Non-goals

- Tidak mengubah smart contract, service blockchain, API internal, atau state
  MetaMask.
- Tidak mengubah struktur navigasi dan alur transaksi.
- Tidak menambah dependency frontend atau framework baru.
- Tidak mengganti struktur konten atau membuat aset visual baru.

## Anti-goals

- Dashboard tidak boleh menjadi landing page marketing yang menyembunyikan data.
- Tidak memakai efek glassmorphism, neon, ornamen kopi berlebihan, atau
  animasi dekoratif yang mengganggu pekerjaan.
- Tidak menambah card bertingkat yang membuat data terasa terfragmentasi.

## Constraints

- Framework tetap Streamlit.
- Data dan aksi tetap berasal dari fungsi yang sudah tersedia.
- CSS utama tetap berada di `ui/styles.css`; komponen reusable tetap di
  `ui/components.py`.
- Bahasa UI tetap Bahasa Indonesia dengan istilah blockchain yang sudah ada.
- Layout harus tetap usable saat tidak ada data atau node blockchain offline.

## Approaches

1. **Refinement visual terarah**: hanya merapikan CSS dan spacing. Risikonya
   rendah, tetapi hierarki dashboard lama tetap terbawa.
2. **Dashboard-first redesign**: memadatkan hero dan menata ulang ringkasan,
   sementara halaman lain hanya mewarisi style global. Terlalu sempit untuk
   permintaan terbaru.
3. **Full UI system refresh (dipilih setelah perluasan scope)**: merapikan
   surface, sidebar, form, tabel, dan alur visual di ketujuh halaman dengan
   komponen bersama. Logic bisnis tetap utuh.

## Design

- Hero menjadi header editorial yang lebih pendek: judul, ringkasan, tiga
  metadata penting, dan ilustrasi tetap dipertahankan tetapi tidak mengambil
  sebagian besar viewport.
- KPI memakai grid stabil empat kolom di desktop dan dua/satu kolom saat
  viewport menyempit. Semua KPI memiliki tinggi dan alignment konsisten.
- Panel chart dan wallet/network memakai surface yang tenang dengan border tipis,
  bukan dekorasi tambahan. Status koneksi tetap terlihat sebagai informasi
  operasional.
- Aktivitas terbaru diberi pemisahan visual yang jelas antara event, actor, dan
  waktu. Quick actions diletakkan setelah aktivitas agar menjadi langkah lanjut
  yang natural.
- CSS akan mengurangi ketergantungan pada gradient, menurunkan radius besar
  untuk surface operasional, dan memperbaiki spacing, typography, hover, focus,
  serta mobile overflow.
- Chart tetap memakai Altair dan data service yang sama.
- Daftar batch dan transaksi memakai filter dengan label yang terlihat dan
  tabel yang dapat digulir secara lokal. Form, stepper, dan panel wallet tetap
  memakai kontrol asli Streamlit agar keyboard dan transaksi tidak terganggu.
- Ilustrasi existing hanya dipakai bila relevan, pada skala yang mendukung
  informasi; tidak ada aset baru.

## Acceptance Criteria

- Dashboard dapat dimuat tanpa perubahan pada service atau kontrak.
- Hero, KPI, chart, wallet/network, activity, dan quick actions tetap tersedia.
- Tidak ada overflow horizontal pada viewport mobile untuk komponen utama.
- Button, form, tabs, expander, dataframe, alert, dan custom component memakai
  visual tokens yang konsisten.
- Python source dapat dikompilasi dan aplikasi dapat dijalankan dengan perintah
  Streamlit yang sudah ada.
- Perubahan dapat ditinjau terutama pada `app_pages/dashboard.py` dan
  `ui/styles.css`, dengan komponen reusable hanya disentuh bila diperlukan.

## Builder Calls

- Tidak menambah dependency baru.
- Tidak mengganti aset ilustrasi yang sudah ada.
- Verifikasi visual dilakukan melalui server Streamlit bila dependency dan node
  lokal tersedia; verifikasi statis tetap dilakukan melalui compile check.
