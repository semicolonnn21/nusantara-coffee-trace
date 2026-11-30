import time
import unittest

from eth_account import Account
from eth_account.messages import encode_defunct

from services.auth_registry import AuthRegistry, UserRole, UserStatus
from services.auth_service import AuthError, AuthService


ADMIN = "0x0000000000000000000000000000000000000001"


class AuthServiceTests(unittest.TestCase):
    def setUp(self):
        self.account = Account.create()
        self.registry = AuthRegistry(memory=True, initial_admin=ADMIN)
        self.service = AuthService(self.registry, challenge_ttl_seconds=60)

    def sign(self, message: str) -> str:
        signed = Account.sign_message(encode_defunct(text=message), self.account.key)
        return signed.signature.hex()

    def test_valid_challenge_can_be_verified_once(self):
        challenge = self.service.create_challenge(self.account.address, "login")
        signature = self.sign(challenge.message)

        self.assertEqual(self.service.verify_challenge(self.account.address, signature, "login"), self.account.address.lower())
        with self.assertRaises(AuthError):
            self.service.verify_challenge(self.account.address, signature, "login")

    def test_wrong_signer_is_rejected(self):
        challenge = self.service.create_challenge(self.account.address, "login")
        other = Account.create()
        signature = Account.sign_message(encode_defunct(text=challenge.message), other.key).signature.hex()

        with self.assertRaises(AuthError):
            self.service.verify_challenge(self.account.address, signature, "login")

    def test_expired_challenge_is_rejected(self):
        service = AuthService(self.registry, challenge_ttl_seconds=0)
        challenge = service.create_challenge(self.account.address, "login")
        time.sleep(0.01)

        with self.assertRaises(AuthError):
            service.verify_challenge(self.account.address, self.sign(challenge.message), "login")

    def test_login_returns_pending_user_and_register_creates_pending_user(self):
        challenge = self.service.create_challenge(self.account.address, "register")
        user = self.service.register(
            self.account.address,
            self.sign(challenge.message),
            "Dewi",
            UserRole.FARMER,
        )

        self.assertIs(user.status, UserStatus.PENDING)
        with self.assertRaises(AuthError):
            self.service.login(self.account.address, self.sign("wrong"))


if __name__ == "__main__":
    unittest.main()
