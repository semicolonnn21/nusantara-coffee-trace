import unittest
from unittest.mock import Mock
from unittest.mock import patch

from services.auth_registry import (
    AuthRegistry,
    RegistryError,
    UserRole,
    UserStatus,
    SupabaseBackend,
    UserRecord,
)


ADMIN = "0x0000000000000000000000000000000000000001"
WALLET = "0x0000000000000000000000000000000000000002"


class AuthRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = AuthRegistry(memory=True, initial_admin=ADMIN)

    def test_initial_admin_is_approved_and_cannot_be_revoked(self):
        user = self.registry.get_user(ADMIN)

        self.assertIs(user.role, UserRole.ADMIN)
        self.assertIs(user.status, UserStatus.APPROVED)
        with self.assertRaises(RegistryError):
            self.registry.revoke(ADMIN, ADMIN)

    def test_registration_excludes_admin_and_approval_is_explicit(self):
        with self.assertRaises(RegistryError):
            self.registry.submit_registration(WALLET, "Dewi", UserRole.ADMIN)

        user = self.registry.submit_registration(WALLET, "Dewi", UserRole.FARMER)
        self.assertIs(user.status, UserStatus.PENDING)
        self.assertIs(self.registry.get_user(WALLET).status, UserStatus.PENDING)

        approved = self.registry.approve(WALLET, ADMIN)
        self.assertIs(approved.status, UserStatus.APPROVED)
        self.assertEqual(approved.approved_by, ADMIN.lower())

    def test_duplicate_registration_updates_pending_profile_only(self):
        self.registry.submit_registration(WALLET, "Dewi", UserRole.FARMER)
        updated = self.registry.submit_registration(WALLET, "Dewi Updated", UserRole.RETAILER)

        self.assertEqual(updated.display_name, "Dewi Updated")
        self.assertIs(updated.role, UserRole.RETAILER)
        self.assertIs(updated.status, UserStatus.PENDING)
        self.assertEqual(len(self.registry.list_users()), 2)

    def test_rejected_user_can_submit_a_new_request_but_approved_user_cannot_change_role(self):
        self.registry.submit_registration(WALLET, "Dewi", UserRole.FARMER)
        self.registry.reject(WALLET, ADMIN)
        reopened = self.registry.submit_registration(WALLET, "Dewi", UserRole.PROCESSOR)
        self.assertIs(reopened.status, UserStatus.PENDING)

        self.registry.approve(WALLET, ADMIN)
        with self.assertRaises(RegistryError):
            self.registry.submit_registration(WALLET, "Dewi", UserRole.RETAILER)

    def test_invalid_admin_configuration_fails_closed(self):
        with self.assertRaises(RegistryError):
            AuthRegistry(memory=True, initial_admin="not-a-wallet")

    def test_existing_initial_admin_must_remain_approved_admin(self):
        class Backend:
            def __init__(self):
                self.user = None

            def get(self, wallet):
                return self.user

            def put(self, user):
                self.user = user

            def list(self):
                return [self.user] if self.user else []

        backend = Backend()
        first = AuthRegistry(initial_admin=ADMIN, backend=backend)
        user = first.get_user(ADMIN)
        user.role = UserRole.FARMER
        with self.assertRaises(RegistryError):
            AuthRegistry(initial_admin=ADMIN, backend=backend)

    def test_supabase_write_error_is_reported_as_registry_error(self):
        table = Mock()
        table.upsert.return_value.execute.side_effect = RuntimeError("42501 permission denied")
        backend = object.__new__(SupabaseBackend)
        backend.table = table
        user = UserRecord(WALLET, "Dewi", UserRole.FARMER, UserStatus.PENDING, "now", "now")

        with self.assertRaisesRegex(RegistryError, "Supabase.*42501"):
            backend.put(user)

    def test_configured_registry_prefers_service_role_secret(self):
        secrets = {
            "SUPABASE_URL": "https://project.supabase.co",
            "SUPABASE_SERVICE_ROLE_KEY": "service-role",
            "SUPABASE_KEY": "anon-key",
            "INITIAL_ADMIN_WALLET": ADMIN,
        }
        with patch("streamlit.secrets", secrets), patch(
            "services.auth_registry.SupabaseBackend"
        ) as backend, patch("services.auth_registry.AuthRegistry"):
            from services.auth_registry import configured_registry

            configured_registry()

        backend.assert_called_once_with(secrets["SUPABASE_URL"], "service-role")


if __name__ == "__main__":
    unittest.main()
