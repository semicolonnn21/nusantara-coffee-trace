import unittest
from pathlib import Path

from ui.network import network_label, offline_hint

ROOT = Path(__file__).resolve().parents[1]
BANNED_LABELS = (
    "Approve",
    "Reject",
    "Revoke",
    "Mint Batch NFT",
    "Transfer Custody",
    "Lihat Detail",
)


class NetworkLabelTests(unittest.TestCase):
    def test_sepolia_chain_has_readable_name(self):
        self.assertEqual(network_label(11155111), "Sepolia")

    def test_local_hardhat_chain_keeps_its_name(self):
        self.assertEqual(network_label(31337), "Hardhat Local")

    def test_unknown_chain_shows_its_id(self):
        self.assertEqual(network_label(8453), "Chain 8453")

    def test_missing_chain_is_explicit(self):
        self.assertEqual(network_label(None), "Jaringan tidak diketahui")


class OfflineHintTests(unittest.TestCase):
    def test_production_hint_names_sepolia_without_hardhat(self):
        hint = offline_hint(True)
        self.assertIn("Sepolia", hint)
        self.assertNotIn("Hardhat", hint)

    def test_development_hint_still_mentions_hardhat(self):
        self.assertIn("hardhat node", offline_hint(False))


class ButtonCopyTests(unittest.TestCase):
    def test_operational_pages_have_no_english_button_labels(self):
        for name in ("admin_users.py", "forms.py", "detail_kopi.py", "batch_card.py"):
            with self.subTest(page=name):
                path = ROOT / "app_pages" / name
                if not path.exists():
                    path = ROOT / "components" / name
                source = path.read_text(encoding="utf-8")
                for label in BANNED_LABELS:
                    self.assertNotIn(label, source, f"{name} masih memakai '{label}'")

    def test_form_helper_does_not_mention_local_demo(self):
        source = (ROOT / "components" / "forms.py").read_text(encoding="utf-8")
        self.assertNotIn("demo lokal", source)


if __name__ == "__main__":
    unittest.main()
