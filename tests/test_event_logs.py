import unittest
from types import SimpleNamespace
from unittest.mock import patch

import services.blockchain as blockchain
from services.batch_service import BatchService
from services.blockchain import (
    clear_cache as clear_blockchain_cache,
    find_contract_deploy_block,
    get_event_chunk_size,
    get_event_start_block,
    rpc_error_message,
)

ADDRESS = "0x0000000000000000000000000000000000000001"


class FakeEth:
    def __init__(self, block_number=300, logs=None):
        self.block_number = block_number
        self.calls = []
        self._logs = logs or []

    def get_logs(self, params):
        self.calls.append(params)
        return [log for log in self._logs if params["fromBlock"] <= log["blockNumber"] <= params["toBlock"]]

    def get_code(self, address, block_identifier):
        return b"\x60\x00" if int(block_identifier) >= 42 else b""


class FakeW3:
    def __init__(self, block_number=300, logs=None):
        self.eth = FakeEth(block_number, logs)


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


class FakeRPCError(RuntimeError):
    def __init__(self, code, message):
        super().__init__(message)
        self.rpc_response = {"error": {"code": code, "message": message}}


class FailingEth(FakeEth):
    def __init__(self, error):
        super().__init__()
        self.error = error

    def get_logs(self, params):
        self.calls.append(params)
        raise self.error


class EventLogTests(unittest.TestCase):
    def setUp(self):
        BatchService._cached_contract_logs.cache_clear()
        find_contract_deploy_block.cache_clear()
        clear_blockchain_cache()

    def tearDown(self):
        BatchService._cached_contract_logs.cache_clear()
        find_contract_deploy_block.cache_clear()
        clear_blockchain_cache()

    def test_contract_logs_are_fetched_in_small_chunks(self):
        service = BatchService()
        service._w3 = FakeW3()
        service._contract_address = ADDRESS

        logs = service._cached_contract_logs(0, 2, 10)

        self.assertEqual(logs, ())
        self.assertEqual(
            service.w3.eth.calls,
            [
                {"address": ADDRESS, "fromBlock": 0, "toBlock": 9},
                {"address": ADDRESS, "fromBlock": 10, "toBlock": 19},
                {"address": ADDRESS, "fromBlock": 20, "toBlock": 29},
            ],
        )

    def test_chunk_fetch_is_clamped_to_current_head(self):
        service = BatchService()
        service._w3 = FakeW3(block_number=25)
        service._contract_address = ADDRESS

        service._cached_contract_logs(20, 2, 10)

        self.assertEqual(
            service.w3.eth.calls,
            [{"address": ADDRESS, "fromBlock": 20, "toBlock": 25}],
        )

    def test_deploy_block_is_found_by_searching_contract_code(self):
        w3 = FakeW3(block_number=100)
        with patch.object(blockchain, "get_web3", return_value=w3):
            self.assertEqual(find_contract_deploy_block("rpc", ADDRESS), 42)

    def test_configured_deploy_block_is_used(self):
        config = {"production": True, "rpc_url": "rpc", "contract_address": ADDRESS}
        with (
            patch.object(blockchain, "get_runtime_config", return_value=config),
            patch.object(blockchain, "_secret", return_value="123456"),
        ):
            self.assertEqual(get_event_start_block(FakeW3(), ADDRESS), 123456)

    def test_local_start_block_comes_from_deployment_file(self):
        config = {"production": False}
        deployment = {"blockNumber": 7}
        with (
            patch.object(blockchain, "get_runtime_config", return_value=config),
            patch.object(blockchain, "get_deployment", return_value=deployment),
        ):
            self.assertEqual(get_event_start_block(FakeW3(), ADDRESS), 7)

    def test_chunk_size_default_matches_provider_limit(self):
        with (
            patch.object(blockchain, "get_runtime_config", return_value={"production": True}),
            patch.object(blockchain, "_secret", return_value=""),
            patch.dict("os.environ", {}, clear=True),
        ):
            self.assertEqual(get_event_chunk_size(), 10)

    def test_rpc_error_hides_endpoint_and_keeps_detail(self):
        error = RuntimeError(
            "400 Client Error: Bad Request for url: https://rpc.example.com/key-secret"
        )
        self.assertNotIn("rpc.example.com", rpc_error_message(error))
        self.assertNotIn("key-secret", rpc_error_message(error))

    def test_rpc_error_extracts_json_rpc_message(self):
        error = SimpleNamespace(
            response=FakeResponse({"error": {"message": "block range too large"}})
        )
        self.assertEqual(rpc_error_message(error), "block range too large")

    def test_pruned_history_error_is_recognized_from_rpc_response(self):
        error = FakeRPCError(4444, "pruned history unavailable")
        self.assertTrue(blockchain.is_pruned_history_error(error))

    def test_other_rpc_errors_are_not_treated_as_pruned_history(self):
        error = FakeRPCError(-32000, "other failure")
        self.assertFalse(blockchain.is_pruned_history_error(error))

    def test_archive_rpc_url_comes_from_secret_or_env(self):
        with (
            patch.object(blockchain, "_secret", return_value="https://archive.rpc"),
            patch.dict("os.environ", {}, clear=True),
        ):
            self.assertEqual(blockchain.get_archive_rpc_url(), "https://archive.rpc")
        with (
            patch.object(blockchain, "_secret", return_value=""),
            patch.dict("os.environ", {"ARCHIVE_RPC_URL": "https://env.rpc"}),
        ):
            self.assertEqual(blockchain.get_archive_rpc_url(), "https://env.rpc")
        with (
            patch.object(blockchain, "_secret", return_value=""),
            patch.dict("os.environ", {}, clear=True),
        ):
            self.assertEqual(blockchain.get_archive_rpc_url(), "")

    def test_archive_chunk_size_defaults_to_ten(self):
        with (
            patch.object(blockchain, "_secret", return_value=""),
            patch.dict("os.environ", {}, clear=True),
        ):
            self.assertEqual(blockchain.get_archive_chunk_size(), 10)

    def test_pruned_history_logs_are_retried_on_archive_in_small_chunks(self):
        error = FakeRPCError(4444, "pruned history unavailable")
        primary = FailingEth(error)
        service = BatchService()
        service._w3 = SimpleNamespace(eth=primary)
        service._contract_address = ADDRESS
        logs = [{"blockNumber": 5}, {"blockNumber": 250}]
        archive = FakeW3(block_number=300, logs=logs)

        with (
            patch("services.batch_service.get_archive_web3", return_value=archive),
            patch("services.batch_service.get_archive_chunk_size", return_value=10),
        ):
            result = service._cached_contract_logs(0, 0, 1000)

        self.assertEqual(
            primary.calls,
            [{"address": ADDRESS, "fromBlock": 0, "toBlock": 300}],
        )
        self.assertEqual(
            archive.eth.calls,
            [
                {"address": ADDRESS, "fromBlock": start, "toBlock": min(start + 9, 300)}
                for start in range(0, 301, 10)
            ],
        )
        self.assertEqual(result, tuple(logs))

    def test_other_rpc_errors_do_not_use_archive(self):
        error = FakeRPCError(-32000, "other failure")
        service = BatchService()
        service._w3 = SimpleNamespace(eth=FailingEth(error))
        service._contract_address = ADDRESS
        archive = FakeW3()

        with (
            patch("services.batch_service.get_archive_web3", return_value=archive),
            self.assertRaises(FakeRPCError),
        ):
            service._cached_contract_logs(0, 0, 1000)

        self.assertEqual(archive.eth.calls, [])

    def test_pruned_history_without_archive_rpc_raises(self):
        error = FakeRPCError(4444, "pruned history unavailable")
        service = BatchService()
        service._w3 = SimpleNamespace(eth=FailingEth(error))
        service._contract_address = ADDRESS

        with (
            patch("services.batch_service.get_archive_web3", return_value=None),
            self.assertRaises(FakeRPCError),
        ):
            service._cached_contract_logs(0, 0, 1000)


if __name__ == "__main__":
    unittest.main()
