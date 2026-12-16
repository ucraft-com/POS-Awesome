import unittest
from unittest.mock import patch

from posawesome.posawesome.api import settings
from posawesome.posawesome.settings import access


class TestSettingsAccess(unittest.TestCase):
    @patch.object(access, "get_pos_roles")
    def test_settings_requires_explicit_administration(self, roles):
        self.assertTrue(access.can_manage_settings("Administrator"))
        self.assertFalse(access.can_manage_settings("Guest"))
        for role in (
            "Sales Manager",
            "Stock Manager",
            "Accounts Manager",
            "Item Manager",
            "POS Manager",
            "POS Awesome Supervisor",
            "Sales User",
        ):
            roles.return_value = {role}
            self.assertFalse(access.can_manage_settings("staff"), role)
        for role in access.SETTINGS_ROLES:
            roles.return_value = {role}
            self.assertTrue(access.can_manage_settings("staff"), role)

    @patch("posawesome.posawesome.api.shifts._open_vouchers")
    @patch.object(settings, "get_authorized_pos_profile")
    @patch.object(settings.frappe, "get_list")
    @patch.object(settings, "require_settings_reader", return_value="manager")
    def test_settings_prefers_only_an_authorized_active_profile(self, reader, profiles, authorize, openings):
        profiles.return_value = [
            settings.frappe._dict(name=name, company="Shop") for name in ("First", "Second")
        ]
        openings.return_value = [{"pos_profile": "Second"}]
        self.assertEqual(settings.get_settings_context()["active_profile"], "Second")
        openings.assert_called_once_with("manager")
        openings.return_value = [{"pos_profile": "Restricted"}]
        self.assertIsNone(settings.get_settings_context()["active_profile"])
        openings.return_value = []
        self.assertIsNone(settings.get_settings_context()["active_profile"])

    @patch.object(settings, "require_settings_reader", side_effect=PermissionError)
    def test_all_center_requests_gate_access_before_loading_profiles(self, gate):
        with self.assertRaises(PermissionError):
            settings.get_settings_context()
        with self.assertRaises(PermissionError):
            settings.get_settings("Shop")
        for save in (
            settings.save_layout_settings,
            settings.save_site_settings,
            settings.save_my_settings,
            settings.save_terminal_settings,
        ):
            with self.assertRaises(PermissionError):
                save("Shop", "A", "revision", {})
        with self.assertRaises(PermissionError):
            settings.authorize_terminal_maintenance("Shop")

    @patch.object(settings, "frappe")
    @patch.object(settings, "_", side_effect=str)
    @patch.object(settings, "require_settings_reader", return_value="manager")
    @patch("posawesome.posawesome.api.terminal_state.get_active_terminal_cashier")
    def test_maintenance_requires_matching_verified_cashier(self, cashier, gate, translate, api):
        api.throw.side_effect = PermissionError
        cashier.return_value = "manager"
        self.assertTrue(settings.authorize_terminal_maintenance("Shop"))
        cashier.assert_called_once_with("Shop")
        cashier.return_value = "other"
        with self.assertRaises(PermissionError):
            settings.authorize_terminal_maintenance("Shop")
