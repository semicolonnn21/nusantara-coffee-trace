import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from services.auth_registry import UserRecord, UserRole, UserStatus
from ui.auth import render_auth_flow
from utils.state import SessionState

WALLET = "0x0000000000000000000000000000000000000002"


class FakeAuthService:
    def __init__(self, user):
        self.user = user
        self.login_calls = []
        self.register_calls = []
        self.challenge = SimpleNamespace(
            wallet_address=WALLET,
            purpose="login",
            message="challenge",
            expires_at=time.time() + 300,
            nonce="nonce",
        )

    def create_challenge(self, wallet_address, purpose):
        return self.challenge

    def restore_challenge(self, challenge):
        self.challenge = challenge

    def login(self, wallet_address, signature):
        self.login_calls.append((wallet_address, signature))
        return self.user

    def register(self, wallet_address, signature, display_name, role):
        self.register_calls.append((wallet_address, signature, display_name, role))
        return self.user


class AuthFlowTests(unittest.TestCase):
    def tearDown(self):
        SessionState.clear()

    def test_account_is_kept_until_the_signature_rerun_is_processed(self):
        user = UserRecord(WALLET, "User", UserRole.ADMIN, UserStatus.APPROVED, "now", "now")
        service = FakeAuthService(user)
        component_results = [
            SimpleNamespace(account=WALLET, signature=""),
            SimpleNamespace(account="", signature="0xsignature"),
        ]

        with (
            patch("ui.auth.get_auth_service", return_value=service),
            patch("ui.auth.render_auth_wallet", side_effect=component_results),
            patch("ui.auth.configured_session_secret", return_value="secret"),
            patch("ui.auth.issue_session_token", return_value="session-token"),
        ):
            render_auth_flow(purpose="login", key="login_wallet")
            render_auth_flow(purpose="login", key="login_wallet")

        self.assertEqual(service.login_calls, [(WALLET, "0xsignature")])
        self.assertEqual(SessionState.get("auth_session_token"), "session-token")
        self.assertIs(SessionState.get_auth_user(), user)
        self.assertEqual(SessionState.get("auth_challenge"), None)

    def test_account_is_not_reused_after_a_successful_flow(self):
        user = UserRecord(WALLET, "User", UserRole.ADMIN, UserStatus.APPROVED, "now", "now")
        service = FakeAuthService(user)
        component_results = [
            SimpleNamespace(account=WALLET, signature=""),
            SimpleNamespace(account="", signature="0xsignature"),
            SimpleNamespace(account="", signature=""),
        ]

        with (
            patch("ui.auth.get_auth_service", return_value=service),
            patch("ui.auth.render_auth_wallet", side_effect=component_results),
            patch("ui.auth.configured_session_secret", return_value="secret"),
            patch("ui.auth.issue_session_token", return_value="session-token"),
        ):
            render_auth_flow(purpose="login", key="login_wallet")
            render_auth_flow(purpose="login", key="login_wallet")
            render_auth_flow(purpose="login", key="login_wallet")

        self.assertEqual(len(service.login_calls), 1)
        self.assertIsNone(SessionState.get("auth_challenge"))
