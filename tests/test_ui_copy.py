import unittest

from ui.network import network_label, offline_hint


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


if __name__ == "__main__":
    unittest.main()
