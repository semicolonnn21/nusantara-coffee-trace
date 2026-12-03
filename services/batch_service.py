from functools import lru_cache
from typing import Any

from web3 import Web3
from web3.contract import Contract

from config.constants import EVENT_META, STATUS_LABELS, STATUS_NAMES
from services.blockchain import (
    get_archive_chunk_size,
    get_archive_web3,
    get_event_chunk_size,
    get_event_start_block,
    get_rpc_url,
    get_web3,
    is_pruned_history_error,
    load_contract,
    rpc_error_message,
)


def _clean_value(value):
    if isinstance(value, bytes):
        return "0x" + value.hex()
    if isinstance(value, int):
        return int(value)
    return value


class BatchService:
    def __init__(self):
        self._w3 = None
        self._contract = None
        self._contract_address = None

    @property
    def w3(self) -> Web3:
        if self._w3 is None:
            self._w3 = get_web3()
        return self._w3

    @property
    def contract(self) -> Contract:
        if self._contract is None:
            self._contract, self._contract_address = load_contract(self.w3)
        return self._contract

    @property
    def contract_address(self) -> str:
        if self._contract_address is None:
            self._contract, self._contract_address = load_contract(self.w3)
        return self._contract_address

    def reset(self) -> None:
        self._cached_contract_logs.cache_clear()
        self._w3 = None
        self._contract = None
        self._contract_address = None

    def get_network_info(self) -> dict[str, Any]:
        return {
            "rpc_url": get_rpc_url(),
            "chain_id": int(self.w3.eth.chain_id),
            "block_number": int(self.w3.eth.block_number),
            "gas_price": int(self.w3.eth.gas_price),
            "contract_address": self.contract_address,
        }

    def get_batch(self, token_id: int) -> dict[str, Any]:
        result = self.contract.functions.getBatch(int(token_id)).call()
        status_code = int(result[4])

        return {
            "token_id": int(result[0]),
            "coffee_name": result[1],
            "origin": result[2],
            "quantity": int(result[3]),
            "status": status_code,
            "status_name": STATUS_NAMES.get(status_code, "UNKNOWN"),
            "status_label": STATUS_LABELS.get(status_code, "Tidak diketahui"),
            "created_at": int(result[5]),
        }

    def get_batch_owner(self, token_id: int) -> str:
        return self.contract.functions.getBatchOwner(int(token_id)).call()

    def get_pending_receiver(self, token_id: int) -> str:
        return self.contract.functions.pendingReceiver(int(token_id)).call()

    def get_token_uri(self, token_id: int) -> str:
        return self.contract.functions.tokenURI(int(token_id)).call()

    def get_history_count(self, token_id: int) -> int:
        return int(self.contract.functions.getHistoryCount(int(token_id)).call())

    def get_history(self, token_id: int) -> list[dict[str, Any]]:
        count = self.get_history_count(token_id)
        histories = []

        for index in range(count):
            result = self.contract.functions.getHistory(int(token_id), index).call()
            histories.append(
                {
                    "index": index,
                    "action": result[0],
                    "actor": result[1],
                    "timestamp": int(result[2]),
                }
            )

        return histories

    def is_valid_transition(self, old_status: int, new_status: int) -> bool:
        return bool(
            self.contract.functions.isValidTransition(
                int(old_status),
                int(new_status),
            ).call()
        )

    def get_my_coffee_count(self, account: str) -> int:
        if not account:
            return 0
        return int(self.contract.functions.balanceOf(account).call())

    def get_balance(self, account: str) -> int:
        if not account:
            return 0
        return int(self.w3.eth.get_balance(account))

    def _block_timestamp(self, block_number: int, cache: dict[int, int]) -> int:
        if block_number not in cache:
            block = self.w3.eth.get_block(block_number)
            cache[block_number] = int(block["timestamp"])
        return cache[block_number]

    def _get_contract_logs(self, params: dict[str, Any]) -> list:
        try:
            return self.w3.eth.get_logs(params)
        except Exception as error:
            if not is_pruned_history_error(error):
                raise
            archive = get_archive_web3()
            if archive is None:
                raise

            logs = []
            archive_chunk = get_archive_chunk_size()
            start = int(params["fromBlock"])
            end = int(params["toBlock"])
            for chunk_start in range(start, end + 1, archive_chunk):
                chunk_end = min(chunk_start + archive_chunk - 1, end)
                logs.extend(
                    archive.eth.get_logs(
                        {
                            **params,
                            "fromBlock": chunk_start,
                            "toBlock": chunk_end,
                        }
                    )
                )
            return logs

    @lru_cache(maxsize=8)
    def _cached_contract_logs(
        self,
        from_block: int,
        bucket: int,
        chunk_size: int,
    ) -> tuple:
        end_block = min((bucket + 1) * chunk_size - 1, int(self.w3.eth.block_number))
        logs = []
        current = int(from_block)
        while current <= end_block:
            stop = min(current + chunk_size - 1, end_block)
            logs.extend(
                self._get_contract_logs(
                    {
                        "address": self.contract_address,
                        "fromBlock": current,
                        "toBlock": stop,
                    }
                )
            )
            current = stop + 1
        return tuple(logs)

    def _event_rows(
        self,
        event_name: str,
        token_id: int | None = None,
        from_block: int | None = None,
        to_block: int | str = "latest",
    ) -> list[dict[str, Any]]:
        event_class = getattr(self.contract.events, event_name, None)
        if event_class is None:
            return []

        if from_block is None:
            from_block = get_event_start_block(self.w3, self.contract_address)
        from_block = int(from_block)
        if isinstance(to_block, str) and to_block == "latest":
            to_block = int(self.w3.eth.block_number)
        to_block = int(to_block)

        chunk_size = get_event_chunk_size()
        bucket = to_block // chunk_size
        try:
            all_logs = self._cached_contract_logs(from_block, bucket, chunk_size)
            topic = Web3.to_bytes(hexstr=str(event_class().topic))
            logs = [
                log
                for log in all_logs
                if int(log["blockNumber"]) <= to_block
                and log["topics"]
                and bytes(log["topics"][0]) == topic
            ]
        except Exception as error:
            raise RuntimeError(
                f"Gagal membaca event {event_name}: {rpc_error_message(error)}"
            ) from error

        timestamp_cache: dict[int, int] = {}
        rows = []

        for log in logs:
            decoded = event_class().process_log(log)
            args = {
                key: _clean_value(value)
                for key, value in dict(decoded["args"]).items()
            }
            event_token_id = args.get("tokenId")

            if token_id is not None:
                if event_token_id is None or int(event_token_id) != int(token_id):
                    continue

            block_number = int(log["blockNumber"])
            timestamp = self._block_timestamp(block_number, timestamp_cache)
            actor = (
                args.get("actor")
                or args.get("sender")
                or args.get("receiver")
                or args.get("owner")
                or args.get("previousOwner")
                or args.get("from")
                or ""
            )

            rows.append(
                {
                    "event": event_name,
                    "event_label": EVENT_META.get(event_name, {}).get(
                        "label",
                        event_name,
                    ),
                    "token_id": int(event_token_id) if event_token_id is not None else None,
                    "block": block_number,
                    "log_index": int(log.get("logIndex", 0)),
                    "transaction": log["transactionHash"].hex(),
                    "actor": actor,
                    "from": args.get("from", ""),
                    "to": args.get("to", ""),
                    "timestamp": timestamp,
                    "args": args,
                }
            )

        return rows

    def get_event_logs(
        self,
        event_name: str,
        token_id: int | None = None,
        from_block: int | None = None,
        to_block: int | str = "latest",
    ) -> list[dict[str, Any]]:
        return self._event_rows(
            event_name=event_name,
            token_id=token_id,
            from_block=from_block,
            to_block=to_block,
        )

    def get_all_events(
        self,
        token_id: int | None = None,
        event_names: list[str] | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        names = event_names or list(EVENT_META.keys())
        rows: list[dict[str, Any]] = []

        for event_name in names:
            rows.extend(self.get_event_logs(event_name, token_id=token_id))

        rows.sort(
            key=lambda row: (row["block"], row["log_index"]),
            reverse=True,
        )

        if limit is not None:
            return rows[: int(limit)]
        return rows

    def get_recent_activity(self, limit: int = 8) -> list[dict[str, Any]]:
        return self.get_all_events(
            event_names=[
                "BatchCreated",
                "StatusUpdated",
                "CoffeeShipped",
                "CoffeeReceived",
                "CustodyTransferred",
            ],
            limit=limit,
        )

    def get_all_batches(self) -> list[dict[str, Any]]:
        logs = self.get_event_logs("BatchCreated")
        token_ids = sorted(
            {
                int(log["token_id"])
                for log in logs
                if log.get("token_id") is not None
            }
        )

        batches = []
        for token_id in token_ids:
            try:
                batch = self.get_batch(token_id)
                batch["owner"] = self.get_batch_owner(token_id)
                batch["pending_receiver"] = self.get_pending_receiver(token_id)
                batches.append(batch)
            except Exception:
                continue

        return batches

    def get_batches_by_status(self, status: int) -> list[dict[str, Any]]:
        return [
            batch
            for batch in self.get_all_batches()
            if batch["status"] == int(status)
        ]

    def get_stats(self) -> dict[str, Any]:
        batches = self.get_all_batches()
        status_counts = {name: 0 for name in STATUS_NAMES.values()}
        status_counts_by_code = {code: 0 for code in STATUS_NAMES}

        total_quantity = 0
        for batch in batches:
            status_name = STATUS_NAMES.get(batch["status"], "UNKNOWN")
            status_counts[status_name] = status_counts.get(status_name, 0) + 1
            status_counts_by_code[batch["status"]] = (
                status_counts_by_code.get(batch["status"], 0) + 1
            )
            total_quantity += int(batch["quantity"])

        return {
            "total_batches": len(batches),
            "total_quantity": total_quantity,
            "active_batches": sum(
                1 for batch in batches if batch["status"] < 6
            ),
            "sold_batches": status_counts_by_code.get(6, 0),
            "in_transit": status_counts_by_code.get(3, 0),
            "status_counts": status_counts,
            "status_counts_by_code": status_counts_by_code,
            "latest_block": int(self.w3.eth.block_number),
            "chain_id": int(self.w3.eth.chain_id),
            "contract_address": self.contract_address,
        }

    def build_create_batch(
        self,
        coffee_name: str,
        origin: str,
        quantity: int,
        metadata_uri: str,
    ):
        return self.contract.functions.createBatch(
            coffee_name,
            origin,
            int(quantity),
            metadata_uri,
        )

    def build_update_status(self, token_id: int, new_status: int):
        return self.contract.functions.updateStatus(int(token_id), int(new_status))

    def build_ship(self, token_id: int, receiver: str):
        return self.contract.functions.shipCoffee(
            int(token_id),
            Web3.to_checksum_address(receiver),
        )

    def build_receive(self, token_id: int):
        return self.contract.functions.receiveCoffee(int(token_id))

    def build_transfer_custody(self, token_id: int, new_owner: str):
        return self.contract.functions.transferCustody(
            int(token_id),
            Web3.to_checksum_address(new_owner),
        )


_batch_service = None


def get_batch_service() -> BatchService:
    global _batch_service
    if _batch_service is None:
        _batch_service = BatchService()
    return _batch_service
