import json
import os
import re
from functools import lru_cache
from pathlib import Path

import streamlit as st
from web3 import Web3
from web3.contract import Contract

from ui.network import offline_hint

from config.constants import (
    ARTIFACT_PATH,
    DEFAULT_RPC_URL,
    DEPLOYMENT_PATH,
    PROJECT_DIR,
)

try:
    from dotenv import load_dotenv

    load_dotenv(PROJECT_DIR / ".env")
except ImportError:
    pass

RPC_URL = (os.getenv("RPC_URL") or DEFAULT_RPC_URL).strip()
PRIVATE_KEY = (os.getenv("PRIVATE_KEY") or "").strip()


class BlockchainError(Exception):
    pass


class ContractNotFoundError(BlockchainError):
    pass


class BlockchainConnectionError(BlockchainError):
    pass


class InvalidPrivateKeyError(BlockchainError):
    pass


ConnectionError = BlockchainConnectionError


def _secret(name: str) -> str:
    try:
        value = st.secrets.get(name, "")
    except Exception:
        value = ""
    return str(value).strip() if value else ""


def get_runtime_config() -> dict[str, object]:
    sepolia_rpc_url = _secret("SEPOLIA_RPC_URL")
    contract_address = _secret("CONTRACT_ADDRESS")
    production = bool(sepolia_rpc_url or contract_address)

    if production and not sepolia_rpc_url:
        raise BlockchainConnectionError(
            "SEPOLIA_RPC_URL belum diatur pada Streamlit Secrets."
        )
    if production and not contract_address:
        raise ContractNotFoundError(
            "CONTRACT_ADDRESS belum diatur pada Streamlit Secrets."
        )

    deployment = get_deployment() if not production else {}
    return {
        "production": production,
        "rpc_url": sepolia_rpc_url if production else RPC_URL,
        "contract_address": contract_address if production else deployment["address"],
        "expected_chain_id": 11155111 if production else deployment.get("chainId"),
        "abi_path": PROJECT_DIR / "contracts" / "CoffeeTraceability.json"
        if production
        else ARTIFACT_PATH,
    }


def get_event_chunk_size() -> int:
    default = 10 if get_runtime_config()["production"] else 1000
    raw = _secret("ETH_GETLOGS_CHUNK_SIZE") or os.getenv("ETH_GETLOGS_CHUNK_SIZE", "")
    try:
        size = int(str(raw).strip()) if str(raw).strip() else default
    except ValueError:
        size = default
    return max(1, min(size, 10000))


def get_archive_rpc_url() -> str:
    """Optional archive endpoint used when the primary RPC prunes old logs."""
    raw = _secret("ARCHIVE_RPC_URL") or os.getenv("ARCHIVE_RPC_URL", "")
    return str(raw).strip()


def get_archive_chunk_size() -> int:
    """Archive endpoints such as Alchemy free tier cap eth_getLogs at 10 blocks."""
    raw = _secret("ARCHIVE_GETLOGS_CHUNK_SIZE") or os.getenv(
        "ARCHIVE_GETLOGS_CHUNK_SIZE", ""
    )
    try:
        size = int(str(raw).strip()) if str(raw).strip() else 10
    except ValueError:
        size = 10
    return max(1, min(size, 10000))


@lru_cache(maxsize=4)
def get_archive_web3(rpc_url: str | None = None) -> Web3 | None:
    url = (rpc_url if rpc_url is not None else get_archive_rpc_url()).strip()
    if not url:
        return None
    w3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 10}))
    if not w3.is_connected():
        raise BlockchainConnectionError("RPC arsip tidak dapat dihubungi.")
    validate_chain_id(w3.eth.chain_id, get_runtime_config()["expected_chain_id"])
    return w3


def is_pruned_history_error(error: Exception) -> bool:
    """Detect JSON-RPC 4444 from both web3 8.x and generic error payloads."""
    responses = (
        getattr(error, "rpc_response", None),
        getattr(error, "response", None),
    )
    for response in responses:
        if response is None:
            continue
        try:
            payload = response if isinstance(response, dict) else response.json()
            detail = payload.get("error", {})
            if int(detail.get("code", 0)) == 4444:
                return True
            if "pruned history" in str(detail.get("message", "")).lower():
                return True
        except (AttributeError, TypeError, ValueError):
            continue
    return "pruned history" in str(error).lower()


def rpc_error_message(error: Exception) -> str:
    """Return the RPC error detail without leaking the endpoint URL or API key."""
    response = getattr(error, "response", None)
    if response is not None:
        try:
            detail = response.json().get("error", {}).get("message")
            if detail:
                return str(detail)
        except Exception:
            pass
    message = re.sub(r"\s+for url:\s+\S.*$", "", str(error))
    return re.sub(r"https?://\S+", "<rpc-url>", message).strip()


def _has_contract_code(w3: Web3, address: str, block_number: int) -> bool:
    try:
        code = w3.eth.get_code(
            Web3.to_checksum_address(address),
            block_identifier=block_number,
        )
    except Exception:
        return False
    return bool(code)


@lru_cache(maxsize=8)
def find_contract_deploy_block(rpc_url: str, address: str) -> int:
    """Find the first block where the contract has code, without a configured hint."""
    w3 = get_web3(rpc_url)
    low, high = 0, int(w3.eth.block_number)
    if not _has_contract_code(w3, address, high):
        raise ContractNotFoundError(
            "Kontrak tidak ditemukan pada alamat yang dikonfigurasi."
        )
    while low < high:
        middle = (low + high) // 2
        if _has_contract_code(w3, address, middle):
            high = middle
        else:
            low = middle + 1
    return low


def get_event_start_block(w3: Web3, address: str | None = None) -> int:
    config = get_runtime_config()
    if not config["production"]:
        return int(get_deployment().get("blockNumber", 0) or 0)

    configured = _secret("DEPLOY_BLOCK") or os.getenv("DEPLOY_BLOCK", "")
    if str(configured).strip():
        try:
            return max(0, int(str(configured).strip()))
        except ValueError:
            pass
    return find_contract_deploy_block(
        str(config["rpc_url"]),
        str(address or config["contract_address"]),
    )


def validate_chain_id(chain_id: int, expected_chain_id: int | None) -> None:
    if expected_chain_id is not None and int(chain_id) != int(expected_chain_id):
        raise BlockchainConnectionError(
            f"RPC terhubung ke chain ID {chain_id}, bukan {expected_chain_id}."
        )


@lru_cache(maxsize=4)
def get_web3(rpc_url: str | None = None) -> Web3:
    url = (rpc_url or str(get_runtime_config()["rpc_url"])).strip()
    w3 = Web3(
        Web3.HTTPProvider(
            url,
            request_kwargs={"timeout": 10},
        )
    )

    if not w3.is_connected():
        try:
            production = bool(get_runtime_config()["production"])
        except Exception:
            production = False
        raise BlockchainConnectionError(
            f"Tidak dapat terhubung ke jaringan blockchain. {offline_hint(production)}"
        )

    if rpc_url is None:
        config = get_runtime_config()
        validate_chain_id(w3.eth.chain_id, config["expected_chain_id"])

    return w3


def get_deployment() -> dict:
    if not DEPLOYMENT_PATH.exists():
        raise ContractNotFoundError(
            "deployment.json tidak ditemukan. Jalankan deploy kontrak terlebih dahulu."
        )

    try:
        with open(DEPLOYMENT_PATH, "r", encoding="utf-8") as file:
            deployment = json.load(file)
    except (json.JSONDecodeError, OSError) as error:
        raise ContractNotFoundError(
            "deployment.json tidak dapat dibaca."
        ) from error

    if not deployment.get("address"):
        raise ContractNotFoundError(
            "Alamat kontrak tidak tersedia pada deployment.json."
        )

    return deployment


def load_contract(w3: Web3) -> tuple[Contract, str]:
    config = get_runtime_config()
    abi_path = Path(config["abi_path"])
    if not abi_path.exists():
        raise ContractNotFoundError(
            "ABI smart contract tidak ditemukan. Pastikan contracts/CoffeeTraceability.json tersedia."
        )

    try:
        with open(abi_path, "r", encoding="utf-8") as file:
            artifact = json.load(file)
    except (json.JSONDecodeError, OSError) as error:
        raise ContractNotFoundError(
            "Artifact smart contract tidak dapat dibaca."
        ) from error

    try:
        address = Web3.to_checksum_address(str(config["contract_address"]))
    except (ValueError, TypeError) as error:
        raise ContractNotFoundError(
            "Alamat kontrak pada konfigurasi runtime tidak valid."
        ) from error

    abi = artifact.get("abi")
    if not abi:
        raise ContractNotFoundError("ABI smart contract tidak tersedia.")

    try:
        validate_chain_id(w3.eth.chain_id, config["expected_chain_id"])
        if len(w3.eth.get_code(address)) == 0:
            raise ContractNotFoundError(
                "Smart contract tidak ditemukan pada alamat yang dikonfigurasi. "
                "Periksa CONTRACT_ADDRESS pada Secrets atau jalankan ulang deploy."
            )
    except ContractNotFoundError:
        raise
    except Exception as error:
        raise BlockchainConnectionError(
            "Gagal memeriksa kontrak pada jaringan blockchain."
        ) from error

    contract = w3.eth.contract(address=address, abi=abi)

    return contract, address


def get_account(w3: Web3):
    if not PRIVATE_KEY:
        raise InvalidPrivateKeyError(
            "PRIVATE_KEY belum diatur pada file .env. "
            "Fitur demo/read-only tetap dapat digunakan tanpa private key."
        )

    private_key = PRIVATE_KEY
    if private_key.startswith("0x"):
        private_key = private_key[2:]

    try:
        return w3.eth.account.from_key(private_key)
    except (ValueError, TypeError) as error:
        raise InvalidPrivateKeyError(
            "PRIVATE_KEY pada file .env tidak valid."
        ) from error


def get_rpc_url() -> str:
    return RPC_URL


def clear_cache() -> None:
    get_web3.cache_clear()
    get_archive_web3.cache_clear()
