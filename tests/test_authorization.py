import unittest

from services.auth_registry import UserRecord, UserRole, UserStatus
from services.authorization import AuthorizationError, can_perform


def user(role, status=UserStatus.APPROVED):
    return UserRecord("0x0000000000000000000000000000000000000002", "User", role, status, "now", "now")


class AuthorizationTests(unittest.TestCase):
    def test_anonymous_and_unapproved_users_cannot_perform_actions(self):
        with self.assertRaises(AuthorizationError):
            can_perform(None, "view_traceability")
        self.assertFalse(can_perform(user(UserRole.FARMER, UserStatus.PENDING), "view_traceability"))

    def test_approved_roles_have_explicit_action_matrix(self):
        self.assertTrue(can_perform(user(UserRole.FARMER), "create_batch"))
        self.assertFalse(can_perform(user(UserRole.RETAILER), "create_batch"))
        self.assertTrue(can_perform(user(UserRole.WAREHOUSE), "receive_shipment"))
        self.assertFalse(can_perform(user(UserRole.FARMER), "approve_users"))


if __name__ == "__main__":
    unittest.main()
