import re
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from ui.components import batch_table, hero, kpi_card


ROOT = Path(__file__).resolve().parents[1]


class VisualSystemTests(unittest.TestCase):
    def test_network_and_wallet_cards_render_inside_sidebar(self):
        with patch("services.batch_service.get_batch_service") as service:
            service.return_value.get_network_info.return_value = {
                "chain_id": 31337, "block_number": 1, "contract_address": "0x123"
            }
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
        self.assertFalse(app.exception)
        sidebar_html = " ".join(element.value for element in app.sidebar.get("html"))
        self.assertIn("coffee-sidebar-card", sidebar_html)
        self.assertIn("Jaringan", sidebar_html)
        self.assertIn("Wallet", sidebar_html)

    def test_os_dark_mode_uses_matching_surface_and_text_tokens(self):
        css = (ROOT / "ui/styles.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"@media\s*\(prefers-color-scheme:\s*dark\)\s*\{\s*:root\s*\{")
        config = tomllib.loads((ROOT / ".streamlit/config.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["theme"]["dark"]["primaryColor"], "#315C43")

    def test_dark_empty_state_uses_dark_surface_for_error_details(self):
        css = (ROOT / "ui/styles.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"@media\s*\(prefers-color-scheme:\s*dark\)[\s\S]*?\.coffee-empty\s*\{\s*background:\s*var\(--color-white\)")

    def test_bordered_container_does_not_frame_every_descendant(self):
        css = (ROOT / "ui/styles.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r'div\[data-testid="stContainer"\]\s*>\s*div\s*\{')
        self.assertNotRegex(css, r'div\[data-testid="stContainer"\]\s*\*\s*\{')
        self.assertIn(":focus-visible", css)
        self.assertIn("prefers-reduced-motion: reduce", css)

    def test_hero_and_kpi_render_readable_content(self):
        with patch("ui.components.st.html") as render:
            hero(headline="Kopi <Asal>", highlight="<Asal>", subtitle="Dari kebun", chips=[("Network", "Jaringan", "Sepolia")])
            kpi_card(label="Total batch", value="4", note="NFT kopi tercatat", featured=True)
        hero_markup, kpi_markup = [call.args[0] for call in render.call_args_list]
        self.assertIn("Kopi &lt;Asal&gt;", re.sub(r"</?em>", "", hero_markup))
        self.assertIn("Sepolia", hero_markup)
        self.assertIn("Total batch", kpi_markup)
        self.assertIn("4", kpi_markup)

    def test_hero_and_kpi_have_operational_hierarchy(self):
        css = (ROOT / "ui/styles.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.coffee-hero\s*\{[^}]*padding:\s*clamp\(1\.5rem")
        self.assertRegex(css, r"\.coffee-kpi\s*\{[^}]*min-height:\s*120px")
        dashboard = (ROOT / "app_pages/dashboard.py").read_text(encoding="utf-8")
        self.assertIn('"Ringkasan operasional"', dashboard)
        self.assertIn('"Akses cepat"', dashboard)
        self.assertIn("st.altair_chart", dashboard)
        self.assertIn("render_wallet", dashboard)
        self.assertIn("network_unavailable", dashboard)
        self.assertIn("if stats[\"total_batches\"] == 0:", dashboard)

    def test_mobile_layout_does_not_hide_step_labels(self):
        css = (ROOT / "ui/styles.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r"\.coffee-step-label\s*\{\s*display:\s*none")
        self.assertIn(".coffee-activity-time", css)
        self.assertIn("overflow-wrap: anywhere", css)

    def test_dashboard_has_compact_batch_table(self):
        dashboard = (ROOT / "app_pages" / "dashboard.py").read_text(encoding="utf-8")
        self.assertIn("Batch terbaru", dashboard)
        self.assertIn("Lihat semua →", dashboard)
        self.assertIn("batch_table(", dashboard)
        with patch("ui.components.st.html") as render:
            batch_table([])
        self.assertIn("coffee-batch-table", render.call_args.args[0])

    def test_detail_form_and_admin_have_polish_tokens(self):
        css = (ROOT / "ui" / "styles.css").read_text(encoding="utf-8")
        for selector in (".coffee-stepper", ".coffee-badge", ".coffee-form-grid"):
            self.assertIn(selector, css)
        self.assertIn("@media (max-width: 640px)", css)
        self.assertNotRegex(css, r"\.coffee-step-label\s*\{[^}]*display:\s*none")

    def test_search_filters_keep_visible_labels(self):
        for page in ("daftar_batch.py", "transaksi.py"):
            with self.subTest(page=page):
                source = (ROOT / "app_pages" / page).read_text(encoding="utf-8")
                self.assertNotIn('label_visibility="collapsed"', source)

    def test_pages_use_compact_illustrations_and_reflowing_batch_details(self):
        css = (ROOT / "ui/styles.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.coffee-illustration svg\s*\{[^}]*max-height:\s*180px")
        self.assertIn(".coffee-detail-facts", css)
        self.assertIn(".coffee-filters", css)
        detail = (ROOT / "app_pages/detail_kopi.py").read_text(encoding="utf-8")
        self.assertIn('class="coffee-detail-facts"', detail)
        for page in ("shipping.py", "update_status.py", "detail_kopi.py"):
            with self.subTest(page=page):
                source = (ROOT / "app_pages" / page).read_text(encoding="utf-8")
                self.assertNotIn('st.write("")', source)


if __name__ == "__main__":
    unittest.main()
