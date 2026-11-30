import unittest
from unittest.mock import patch

from services.session_auth import (
    SessionTokenError,
    issue_session_token,
    verify_session_token,
)


WALLET = "0x0000000000000000000000000000000000000002"
SECRET = "test-session-secret"


class SessionAuthTests(unittest.TestCase):
    def test_issued_token_verifies_to_normalized_wallet(self):
        token = issue_session_token(WALLET.upper(), SECRET, ttl_seconds=60)

        self.assertEqual(verify_session_token(token, SECRET), WALLET)

    def test_tampered_token_is_rejected(self):
        token = issue_session_token(WALLET, SECRET, ttl_seconds=60)
        tampered = token[:-1] + ("A" if token[-1] != "A" else "B")

        with self.assertRaises(SessionTokenError):
            verify_session_token(tampered, SECRET)

    def test_expired_token_is_rejected(self):
        with patch("services.session_auth.time.time", return_value=1000):
            token = issue_session_token(WALLET, SECRET, ttl_seconds=10)
        with patch("services.session_auth.time.time", return_value=1011):
            with self.assertRaises(SessionTokenError):
                verify_session_token(token, SECRET)

    def test_malformed_token_and_missing_secret_are_rejected(self):
        with self.assertRaises(SessionTokenError):
            verify_session_token("not-a-token", SECRET)
        with self.assertRaises(SessionTokenError):
            issue_session_token(WALLET, "")
        with self.assertRaises(SessionTokenError):
            verify_session_token("anything", "")

    def test_token_does_not_contain_signature_material(self):
        token = issue_session_token(WALLET, SECRET)

        self.assertNotIn("signature", token.lower())
        self.assertNotIn("private", token.lower())


if __name__ == "__main__":
    unittest.main()
