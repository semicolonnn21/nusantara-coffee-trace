import streamlit as st

from ui.components import hero, section_header

hero(
    headline="Nusantara Coffee Trace",
    highlight="Coffee Trace",
    subtitle="Dari kebun ke cangkir, setiap langkah tercatat transparan di blockchain.",
    chips=[("Network", "Jaringan", "Sepolia"), ("Hash", "Catatan", "Terverifikasi")],
)
section_header("Rantai pasok yang dapat dipercaya", description="Catat asal, perjalanan, custody, dan status batch kopi dalam satu sumber data yang dapat diverifikasi.")
left, right = st.columns(2)
with left:
    st.markdown("### Untuk setiap pelaku rantai pasok")
    st.write("Petani, pengolah, pengelola gudang, dan retailer bekerja dengan identitas wallet yang disetujui admin.")
with right:
    st.markdown("### Masuk dengan wallet")
    st.write("Gunakan MetaMask untuk membuat signature autentikasi. Tidak ada password yang disimpan.")
    st.page_link("app_pages/login.py", label="Masuk dengan MetaMask", icon=":material/login:")
    st.page_link("app_pages/register.py", label="Ajukan pendaftaran", icon=":material/person_add:")
