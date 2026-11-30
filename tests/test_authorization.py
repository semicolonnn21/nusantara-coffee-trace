import unittest
from unittest.mock import patch

from services.auth_registry import UserRecord, UserRole, UserStatus
from services.authorization import (
    AuthorizationError,
    can_perform,
    current_user,
    restore_authenticated_user,
    restore_session_token,
)
from services.session_auth import issue_session_token
from utils.state import SessionState


def user(role, status=UserStatus.APPROVED):
    return UserRecord("0x0000000000000000000000000000000000000002", "User", role, status, "now", "now")


class AuthorizationTests(unittest.TestCase):
    def tearDown(self):
        SessionState.clear()

    def test_anonymous_and_unapproved_users_cannot_perform_actions(self):
        with self.assertRaises(AuthorizationError):
            can_perform(None, "view_traceability")
        self.assertFalse(can_perform(user(UserRole.FARMER, UserStatus.PENDING), "view_traceability"))

    def test_approved_roles_have_explicit_action_matrix(self):
        self.assertTrue(can_perform(user(UserRole.FARMER), "create_batch"))
        self.assertFalse(can_perform(user(UserRole.RETAILER), "create_batch"))
        self.assertTrue(can_perform(user(UserRole.WAREHOUSE), "receive_shipment"))
        self.assertFalse(can_perform(user(UserRole.FARMER), "approve_users"))

    def test_current_user_rehydrates_from_authenticated_wallet(self):
        admin = user(UserRole.ADMIN)
        SessionState.set("auth_user", None)
        SessionState.set("auth_wallet", admin.wallet_address)
        SessionState.set("auth_verified", True)
        registry = type("Registry", (), {"get_user": lambda self, wallet: admin})()

        with patch("services.authorization.configured_registry", return_value=registry):
            self.assertIs(current_user(), admin)
        self.assertIs(SessionState.get_auth_user(), admin)

    def test_connected_wallet_without_verified_auth_cannot_rehydrate_user(self):
        SessionState.set("auth_user", None)
        SessionState.set("auth_wallet", user(UserRole.ADMIN).wallet_address)
        SessionState.set("auth_verified", False)
        self.assertIsNone(current_user())

    def test_restore_error_is_sanitized(self):
        SessionState.set("auth_user", None)
        SessionState.set("auth_wallet", user(UserRole.ADMIN).wallet_address)
        SessionState.set("auth_verified", True)
        registry = type("Registry", (), {"get_user": lambda self, wallet: (_ for _ in ()).throw(RuntimeError("PGRST205 private details"))})()

        with patch("services.authorization.configured_registry", return_value=registry):
            self.assertIsNone(current_user())
        self.assertEqual(SessionState.get("auth_restore_error"), "Supabase auth lookup gagal (PGRST).")

    def test_root_restore_rehydrates_verified_user(self):
        admin = user(UserRole.ADMIN)
        SessionState.set("auth_user", None)
        SessionState.set("auth_wallet", admin.wallet_address)
        SessionState.set("auth_verified", True)
        registry = type("Registry", (), {"get_user": lambda self, wallet: admin})()

        with patch("services.authorization.configured_registry", return_value=registry):
            self.assertIs(restore_authenticated_user(), admin)

    def test_valid_browser_token_rehydrates_approved_user(self):
        admin = user(UserRole.ADMIN)
        token = issue_session_token(admin.wallet_address, "session-secret")
        registry = type("Registry", (), {"get_user": lambda self, wallet: admin})()

        with patch("services.authorization.configured_session_secret", return_value="session-secret"), patch(
            "services.authorization.configured_registry", return_value=registry
        ):
            self.assertIs(restore_session_token(token), admin)
        self.assertTrue(SessionState.get("auth_verified"))

    def test_browser_token_cannot_restore_non_approved_user(self):
        pending = user(UserRole.FARMER, UserStatus.PENDING)
        token = issue_session_token(pending.wallet_address, "session-secret")
        registry = type("Registry", (), {"get_user": lambda self, wallet: pending})()

        with patch("services.authorization.configured_session_secret", return_value="session-secret"), patch(
            "services.authorization.configured_registry", return_value=registry
        ):
            self.assertIsNone(restore_session_token(token))


if __name__ == "__main__":
    unittest.main()
