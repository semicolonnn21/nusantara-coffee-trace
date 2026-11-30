import streamlit as st

from ui.components import hero, section_header

hero(
    headline="Nusantara Coffee Trace",
    highlight="Coffee Trace",
    subtitle="Dari kebun ke cangkir, setiap langkah tercatat transparan di blockchain.",
    chips=[("Coffee", "Traceability", "Sepolia ready"), ("Hash", "Record", "Verifiable")],
)
section_header("Rantai pasok yang dapat dipercaya", description="Catat asal, perjalanan, custody, dan status batch kopi dalam satu sumber data yang dapat diverifikasi.")
left, right = st.columns(2)
with left:
    st.markdown("### Untuk setiap pelaku rantai pasok")
    st.write("Petani, processor, warehouse, dan retailer dapat bekerja dengan identitas wallet yang disetujui admin.")
with right:
    st.markdown("### Masuk dengan wallet")
    st.write("Gunakan MetaMask untuk membuat signature autentikasi. Tidak ada password yang disimpan.")
    st.page_link("app_pages/login.py", label="Login dengan MetaMask", icon=":material/login:")
    st.page_link("app_pages/register.py", label="Ajukan pendaftaran", icon=":material/person_add:")
