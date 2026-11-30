import json
import os
from functools import lru_cache
from pathlib import Path

from web3 import Web3
from web3.contract import Contract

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


@lru_cache(maxsize=4)
def get_web3(rpc_url: str | None = None) -> Web3:
    url = (rpc_url or RPC_URL).strip()
    w3 = Web3(
        Web3.HTTPProvider(
            url,
            request_kwargs={"timeout": 10},
        )
    )

    if not w3.is_connected():
        raise BlockchainConnectionError(
            f"Tidak dapat terhubung ke jaringan blockchain di {url}. "
            "Pastikan Hardhat node sudah berjalan."
        )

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
    if not ARTIFACT_PATH.exists():
        raise ContractNotFoundError(
            "Artifact smart contract tidak ditemukan. Jalankan npx hardhat compile."
        )

    deployment = get_deployment()

    try:
        with open(ARTIFACT_PATH, "r", encoding="utf-8") as file:
            artifact = json.load(file)
    except (json.JSONDecodeError, OSError) as error:
        raise ContractNotFoundError(
            "Artifact smart contract tidak dapat dibaca."
        ) from error

    try:
        address = Web3.to_checksum_address(deployment["address"])
    except (ValueError, TypeError) as error:
        raise ContractNotFoundError(
            "Alamat kontrak pada deployment.json tidak valid."
        ) from error

    abi = artifact.get("abi")
    if not abi:
        raise ContractNotFoundError("ABI smart contract tidak tersedia.")

    try:
        if len(w3.eth.get_code(address)) == 0:
            raise ContractNotFoundError(
                "Smart contract tidak ditemukan pada alamat deployment. "
                "Jalankan ulang deploy setelah Hardhat node dinyalakan."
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
