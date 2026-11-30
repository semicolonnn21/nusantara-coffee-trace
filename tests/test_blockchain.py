import json
import unittest
from pathlib import Path
from unittest.mock import patch

from services import blockchain


ROOT = Path(__file__).resolve().parents[1]


class FakeEth:
    def __init__(self, chain_id=11155111, code=b"\x01", owner=None):
        self.chain_id = chain_id
        self._code = code
        self._owner = owner

    def get_code(self, address):
        return self._code

    def contract(self, address, abi):
        self._owner.created_contract = (address, abi)
        return self._owner.created_contract


class FakeWeb3:
    def __init__(self, chain_id=11155111, code=b"\x01"):
        self.eth = FakeEth(chain_id, code, self)
        self.created_contract = None

class BlockchainConfigurationTests(unittest.TestCase):
    def setUp(self):
        blockchain.get_web3.cache_clear()

    def test_streamlit_secrets_are_production_configuration(self):
        secrets = {
            "SEPOLIA_RPC_URL": "https://rpc.example",
            "CONTRACT_ADDRESS": "0x0000000000000000000000000000000000000001",
        }
        with patch.object(blockchain.st, "secrets", secrets):
            config = blockchain.get_runtime_config()

        self.assertTrue(config["production"])
        self.assertEqual(config["rpc_url"], "https://rpc.example")
        self.assertEqual(config["contract_address"], secrets["CONTRACT_ADDRESS"])
        self.assertEqual(config["expected_chain_id"], 11155111)
        self.assertEqual(
            config["abi_path"], ROOT / "contracts" / "CoffeeTraceability.json"
        )

    def test_wrong_chain_is_rejected_for_production_configuration(self):
        with self.assertRaises(blockchain.BlockchainConnectionError):
            blockchain.validate_chain_id(31337, 11155111)

    def test_invalid_production_contract_address_is_rejected(self):
        secrets = {
            "SEPOLIA_RPC_URL": "https://rpc.example",
            "CONTRACT_ADDRESS": "not-an-address",
        }
        with patch.object(blockchain.st, "secrets", secrets):
            with self.assertRaises(blockchain.ContractNotFoundError):
                blockchain.load_contract(FakeWeb3())

    def test_contract_uses_committed_abi_and_streamlit_address(self):
        address = "0x0000000000000000000000000000000000000001"
        secrets = {
            "SEPOLIA_RPC_URL": "https://rpc.example",
            "CONTRACT_ADDRESS": address,
        }
        fake_w3 = FakeWeb3()
        with patch.object(blockchain.st, "secrets", secrets):
            contract, checksum_address = blockchain.load_contract(fake_w3)

        artifact = json.loads(
            (ROOT / "contracts" / "CoffeeTraceability.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(checksum_address, address)
        self.assertEqual(contract[0], address)
        self.assertEqual(contract[1], artifact["abi"])


if __name__ == "__main__":
    unittest.main()
