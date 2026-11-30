from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from web3 import Web3


class RegistryError(ValueError):
    pass


class UserRole(str, Enum):
    FARMER = "Farmer"
    PROCESSOR = "Processor"
    WAREHOUSE = "Warehouse"
    RETAILER = "Retailer"
    ADMIN = "Admin"


class UserStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REVOKED = "revoked"


@dataclass
class UserRecord:
    wallet_address: str
    display_name: str
    role: UserRole
    status: UserStatus
    created_at: str
    updated_at: str
    approved_at: str | None = None
    approved_by: str | None = None


def normalize_wallet(wallet_address: str) -> str:
    if not isinstance(wallet_address, str) or not Web3.is_address(wallet_address):
        raise RegistryError("Alamat wallet tidak valid.")
    return wallet_address.lower()


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _role(value: UserRole | str) -> UserRole:
    try:
        return value if isinstance(value, UserRole) else UserRole(value)
    except ValueError as error:
        raise RegistryError("Role tidak valid.") from error


def _record_from_dict(value: dict[str, Any]) -> UserRecord:
    return UserRecord(
        wallet_address=normalize_wallet(value["wallet_address"]),
        display_name=str(value["display_name"]),
        role=_role(value["role"]),
        status=UserStatus(value["status"]),
        created_at=str(value["created_at"]),
        updated_at=str(value["updated_at"]),
        approved_at=value.get("approved_at"),
        approved_by=value.get("approved_by"),
    )


class AuthRegistry:
    def __init__(
        self,
        *,
        memory: bool = False,
        initial_admin: str | None = None,
        path: str | Path | None = None,
        backend: Any | None = None,
    ) -> None:
        configured_admin = initial_admin or os.getenv("INITIAL_ADMIN_WALLET")
        if not configured_admin:
            raise RegistryError("INITIAL_ADMIN_WALLET belum dikonfigurasi.")
        self.initial_admin = normalize_wallet(configured_admin)
        self._backend = backend
        self._memory = memory
        self._path = Path(path or os.getenv("AUTH_REGISTRY_PATH", ".streamlit/auth_users.json"))
        self._users: dict[str, UserRecord] = {}
        if backend is None and not memory:
            self._load_file()
        self._ensure_initial_admin()

    def _load_file(self) -> None:
        if not self._path.exists():
            return
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
            self._users = {
                item["wallet_address"]: _record_from_dict(item)
                for item in payload
            }
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise RegistryError("Registry user tidak dapat dibaca.") from error

    def _save_file(self) -> None:
        if self._memory or self._backend is not None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(user) | {"role": user.role.value, "status": user.status.value} for user in self._users.values()]
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        temporary.replace(self._path)

    def _ensure_initial_admin(self) -> None:
        if self._backend is not None:
            existing = self._backend.get(self.initial_admin)
            if existing is None:
                self._backend.put(self._admin_record())
            elif existing.role is not UserRole.ADMIN or existing.status is not UserStatus.APPROVED:
                raise RegistryError("Konfigurasi admin awal tidak cocok dengan registry.")
            return
        existing = self._users.get(self.initial_admin)
        if existing is None:
            self._users[self.initial_admin] = self._admin_record()
            self._save_file()
        elif existing.role is not UserRole.ADMIN or existing.status is not UserStatus.APPROVED:
            raise RegistryError("Konfigurasi admin awal tidak cocok dengan registry.")

    def _admin_record(self) -> UserRecord:
        now = _now()
        return UserRecord(
            wallet_address=self.initial_admin,
            display_name="Initial Admin",
            role=UserRole.ADMIN,
            status=UserStatus.APPROVED,
            created_at=now,
            updated_at=now,
            approved_at=now,
            approved_by=self.initial_admin,
        )

    def get_user(self, wallet_address: str) -> UserRecord | None:
        wallet = normalize_wallet(wallet_address)
        return self._backend.get(wallet) if self._backend is not None else self._users.get(wallet)

    def list_users(self) -> list[UserRecord]:
        users = self._backend.list() if self._backend is not None else list(self._users.values())
        return sorted(users, key=lambda user: user.created_at)

    def _put(self, user: UserRecord) -> UserRecord:
        if self._backend is not None:
            self._backend.put(user)
        else:
            self._users[user.wallet_address] = user
            self._save_file()
        return user

    def _require_admin(self, admin_wallet: str) -> str:
        wallet = normalize_wallet(admin_wallet)
        admin = self.get_user(wallet)
        if not admin or admin.status is not UserStatus.APPROVED or admin.role is not UserRole.ADMIN:
            raise RegistryError("Hanya admin aktif yang dapat melakukan tindakan ini.")
        return wallet

    def submit_registration(self, wallet_address: str, display_name: str, role: UserRole | str) -> UserRecord:
        wallet = normalize_wallet(wallet_address)
        role = _role(role)
        if role is UserRole.ADMIN:
            raise RegistryError("Role Admin hanya dapat diberikan melalui konfigurasi atau admin.")
        display_name = display_name.strip()
        if not display_name or len(display_name) > 80:
            raise RegistryError("Nama wajib diisi dan maksimal 80 karakter.")
        existing = self.get_user(wallet)
        if existing and existing.status is UserStatus.APPROVED:
            raise RegistryError("Akun yang sudah disetujui tidak dapat mengubah role melalui register.")
        now = _now()
        user = UserRecord(
            wallet_address=wallet,
            display_name=display_name,
            role=role,
            status=UserStatus.PENDING,
            created_at=existing.created_at if existing else now,
            updated_at=now,
        )
        return self._put(user)

    def approve(self, wallet_address: str, admin_wallet: str) -> UserRecord:
        approver = self._require_admin(admin_wallet)
        user = self.get_user(wallet_address)
        if not user or user.status is not UserStatus.PENDING:
            raise RegistryError("Hanya pendaftaran pending yang dapat disetujui.")
        now = _now()
        user.status = UserStatus.APPROVED
        user.updated_at = now
        user.approved_at = now
        user.approved_by = approver
        return self._put(user)

    def reject(self, wallet_address: str, admin_wallet: str) -> UserRecord:
        self._require_admin(admin_wallet)
        user = self.get_user(wallet_address)
        if not user or user.status is not UserStatus.PENDING:
            raise RegistryError("Hanya pendaftaran pending yang dapat ditolak.")
        user.status = UserStatus.REJECTED
        user.updated_at = _now()
        return self._put(user)

    def revoke(self, wallet_address: str, admin_wallet: str) -> UserRecord:
        self._require_admin(admin_wallet)
        wallet = normalize_wallet(wallet_address)
        if wallet == self.initial_admin:
            raise RegistryError("Admin awal tidak dapat dicabut.")
        user = self.get_user(wallet)
        if not user or user.status is not UserStatus.APPROVED:
            raise RegistryError("Hanya akun approved yang dapat dicabut.")
        user.status = UserStatus.REVOKED
        user.updated_at = _now()
        return self._put(user)

    def is_admin(self, wallet_address: str) -> bool:
        user = self.get_user(wallet_address)
        return bool(user and user.role is UserRole.ADMIN and user.status is UserStatus.APPROVED)


class SupabaseBackend:
    """Small adapter for the users table created in Supabase."""

    def __init__(self, url: str, key: str) -> None:
        try:
            from supabase import create_client
        except ImportError as error:
            raise RegistryError("Dependency supabase belum terpasang.") from error
        self.table = create_client(url, key).table("auth_users")

    def get(self, wallet: str) -> UserRecord | None:
        try:
            response = self.table.select("*").eq("wallet_address", wallet).limit(1).execute()
        except Exception as error:
            raise RegistryError(f"Supabase gagal membaca user: {error}") from error
        rows = response.data or []
        return _record_from_dict(rows[0]) if rows else None

    def list(self) -> list[UserRecord]:
        try:
            response = self.table.select("*").order("created_at").execute()
        except Exception as error:
            raise RegistryError(f"Supabase gagal membaca daftar user: {error}") from error
        return [_record_from_dict(row) for row in (response.data or [])]

    def put(self, user: UserRecord) -> None:
        payload = asdict(user) | {"role": user.role.value, "status": user.status.value}
        try:
            self.table.upsert(payload, on_conflict="wallet_address").execute()
        except Exception as error:
            raise RegistryError(f"Supabase gagal menyimpan user: {error}") from error


def configured_registry(*, memory: bool = False, initial_admin: str | None = None) -> AuthRegistry:
    """Build the configured registry; Community Cloud should use Supabase secrets."""
    import streamlit as st

    def secret(name: str) -> str:
        try:
            return str(st.secrets.get(name, ""))
        except Exception:
            return os.getenv(name, "")

    url = secret("SUPABASE_URL")
    key = secret("SUPABASE_SERVICE_ROLE_KEY") or secret("SUPABASE_KEY")
    backend = SupabaseBackend(url, key) if url and key and not memory else None
    return AuthRegistry(memory=memory, initial_admin=initial_admin or secret("INITIAL_ADMIN_WALLET"), backend=backend)
