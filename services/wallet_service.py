import hashlib
from typing import Any
from uuid import uuid4

from web3 import Web3

from config.constants import GAS_LIMIT, PRIORITY_FEE_GWEI
from services.blockchain import get_web3


class WalletService:
    def __init__(self):
        self._w3 = None

    @property
    def w3(self) -> Web3:
        if self._w3 is None:
            self._w3 = get_web3()
        return self._w3

    def get_chain_id(self) -> int:
        return int(self.w3.eth.chain_id)

    def get_chain_id_hex(self) -> str:
        return hex(self.get_chain_id())

    def get_tx_data(self, contract_function) -> str:
        return contract_function._encode_transaction_data()

    def make_request_id(
        self,
        action: str,
        tx_data: str,
        expected_account: str = "",
        token_id: int | None = None,
    ) -> str:
        payload = "|".join(
            [
                action,
                str(token_id if token_id is not None else ""),
                expected_account.lower(),
                tx_data,
                uuid4().hex,
            ]
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]

    def build_pending_action(
        self,
        *,
        action: str,
        contract_function,
        contract_address: str,
        action_label: str,
        success_message: str,
        expected_account: str = "",
        expected_label: str = "Pihak yang berhak",
        token_id: int | None = None,
    ) -> dict[str, Any]:
        tx_data = self.get_tx_data(contract_function)
        request_id = self.make_request_id(
            action=action,
            tx_data=tx_data,
            expected_account=expected_account,
            token_id=token_id,
        )

        return {
            "action": action,
            "token_id": int(token_id) if token_id is not None else None,
            "tx_data": tx_data,
            "request_id": request_id,
            "contract_address": contract_address,
            "expected_account": expected_account or "",
            "expected_label": expected_label,
            "action_label": action_label,
            "success_message": success_message,
        }

    def send_transaction(
        self,
        contract_function,
        account,
        gas_limit: int = GAS_LIMIT,
    ) -> tuple[str, Any]:
        contract_function.call({"from": account.address})

        transaction = {
            "from": account.address,
            "nonce": self.w3.eth.get_transaction_count(
                account.address,
                "pending",
            ),
            "chainId": self.w3.eth.chain_id,
            "gas": gas_limit,
        }

        block = self.w3.eth.get_block("latest")
        base_fee = block.get("baseFeePerGas")

        if base_fee is not None:
            priority_fee = self.w3.to_wei(PRIORITY_FEE_GWEI, "gwei")
            transaction["maxPriorityFeePerGas"] = priority_fee
            transaction["maxFeePerGas"] = int(base_fee * 2) + priority_fee
        else:
            transaction["gasPrice"] = self.w3.eth.gas_price

        built_transaction = contract_function.build_transaction(transaction)
        signed_transaction = account.sign_transaction(built_transaction)
        raw_transaction = getattr(
            signed_transaction,
            "raw_transaction",
            signed_transaction.rawTransaction,
        )

        tx_hash = self.w3.eth.send_raw_transaction(raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

        return tx_hash.hex(), receipt


_wallet_service = None


def get_wallet_service() -> WalletService:
    global _wallet_service
    if _wallet_service is None:
        _wallet_service = WalletService()
    return _wallet_service
