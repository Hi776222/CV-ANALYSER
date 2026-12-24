import unittest
from types import SimpleNamespace

from governance.security.permissions import IsCandidateOrAdministrator


class FakeGroups:
    def __init__(self, roles):
        self.roles = roles

    def values_list(self, *args, **kwargs):
        return self.roles


class TestRBACPermissions(unittest.TestCase):

    def setUp(self):
        self.permission = IsCandidateOrAdministrator()

    def check_role(self, roles, authenticated=True, superuser=False):
        user = SimpleNamespace(
            is_authenticated=authenticated,
            is_superuser=superuser,
            groups=FakeGroups(roles),
        )
        request = SimpleNamespace(user=user)
        return self.permission.has_permission(request, None)

    def test_candidate_allowed(self):
        self.assertTrue(self.check_role(["candidate"]))

    def test_administrator_allowed(self):
        self.assertTrue(self.check_role(["administrator"]))

    def test_recruiter_denied(self):
        self.assertFalse(self.check_role(["recruiter"]))

    def test_data_analyst_denied(self):
        self.assertFalse(self.check_role(["data_analyst"]))

    def test_data_engineer_denied(self):
        self.assertFalse(self.check_role(["data_engineer"]))

    def test_user_without_group_defaults_to_candidate(self):
        self.assertTrue(self.check_role([]))

    def test_anonymous_user_denied(self):
        self.assertFalse(self.check_role([], authenticated=False))

    def test_superuser_allowed(self):
        self.assertTrue(self.check_role([], superuser=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
