from __future__ import annotations

import secrets
import time
from dataclasses import dataclass

from eth_account import Account
from eth_account.messages import encode_defunct

from services.auth_registry import (
    AuthRegistry,
    RegistryError,
    UserRecord,
    UserRole,
    UserStatus,
    normalize_wallet,
)


class AuthError(ValueError):
    pass


@dataclass(frozen=True)
class Challenge:
    wallet_address: str
    purpose: str
    message: str
    expires_at: float
    nonce: str


class AuthService:
    def __init__(self, registry: AuthRegistry, *, challenge_ttl_seconds: int = 300) -> None:
        self.registry = registry
        self.challenge_ttl_seconds = max(0, int(challenge_ttl_seconds))
        self._challenges: dict[tuple[str, str], Challenge] = {}

    def create_challenge(self, wallet_address: str, purpose: str) -> Challenge:
        wallet = normalize_wallet(wallet_address)
        if purpose not in {"login", "register"}:
            raise AuthError("Tujuan autentikasi tidak valid.")
        nonce = secrets.token_urlsafe(24)
        expires_at = time.time() + self.challenge_ttl_seconds
        message = (
            "Nusantara Coffee Trace meminta tanda tangan untuk autentikasi.\n"
            f"Wallet: {wallet}\n"
            f"Tujuan: {purpose}\n"
            f"Nonce: {nonce}\n"
            f"Berlaku sampai: {int(expires_at)}"
        )
        challenge = Challenge(wallet, purpose, message, expires_at, nonce)
        self._challenges[(wallet, purpose)] = challenge
        return challenge

    def restore_challenge(self, challenge: Challenge) -> None:
        if challenge.expires_at >= time.time():
            self._challenges[(challenge.wallet_address, challenge.purpose)] = challenge

    def verify_challenge(self, wallet_address: str, signature: str, purpose: str) -> str:
        wallet = normalize_wallet(wallet_address)
        challenge = self._challenges.pop((wallet, purpose), None)
        if challenge is None or challenge.expires_at < time.time():
            raise AuthError("Challenge tidak valid atau sudah kedaluwarsa.")
        try:
            recovered = Account.recover_message(
                encode_defunct(text=challenge.message), signature=signature
            )
        except (TypeError, ValueError) as error:
            raise AuthError("Signature MetaMask tidak valid.") from error
        if recovered.lower() != wallet:
            raise AuthError("Signature tidak berasal dari wallet yang diminta.")
        return wallet

    def login(self, wallet_address: str, signature: str) -> UserRecord:
        wallet = self.verify_challenge(wallet_address, signature, "login")
        user = self.registry.get_user(wallet)
        if user is None:
            raise AuthError("Wallet belum terdaftar. Silakan register terlebih dahulu.")
        if user.status is not UserStatus.APPROVED:
            raise AuthError(f"Akun belum dapat masuk karena statusnya {user.status.value}.")
        return user

    def register(
        self,
        wallet_address: str,
        signature: str,
        display_name: str,
        role: UserRole | str,
    ) -> UserRecord:
        wallet = self.verify_challenge(wallet_address, signature, "register")
        try:
            return self.registry.submit_registration(wallet, display_name, role)
        except RegistryError as error:
            raise AuthError(str(error)) from error
