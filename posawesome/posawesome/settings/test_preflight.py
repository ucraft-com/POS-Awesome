import unittest
from types import SimpleNamespace
from unittest.mock import patch

from posawesome.posawesome.settings import preflight


class TestLayoutPreflight(unittest.TestCase):
    def profile(self, name, value):
        field = SimpleNamespace(fieldtype="Check", is_virtual=0)
        return SimpleNamespace(
            name=name,
            company=name,
            disabled=int(name == "B"),
            meta=SimpleNamespace(get_field=lambda key: field),
            get=lambda key: value,
        )

    @patch.object(preflight, "frappe")
    def test_preserves_zero_and_separate_disabled_setup(self, api):
        api.session.user = "Administrator"
        api.get_all.return_value = ["A", "B"]
        api.get_doc.side_effect = lambda dt, name: self.profile(name, int(name == "B"))
        report = preflight.layout_report()
        self.assertEqual(report["profiles_with_issues"], 0)
        a, b = report["profiles"]
        self.assertEqual(a["values"], dict.fromkeys(preflight.LAYOUT_FLAGS, 0))
        self.assertEqual(b["values"], dict.fromkeys(preflight.LAYOUT_FLAGS, 1))
        self.assertEqual(b["disabled"], 1)
        api.db.commit.assert_not_called()

    def test_no_defaults_for_missing_incompatible_or_invalid_values(self):
        for value, issue in ((None, "unset"), ("0", "invalid_value"), (2, "invalid_value")):
            doc = self.profile("A", value)
            row = preflight.inspect_layout(doc)
            self.assertEqual(row["values"], {})
            self.assertEqual(set(row["issues"].values()), {issue})
        for field, issue in (
            (None, "missing_field"),
            (SimpleNamespace(fieldtype="Data"), "incompatible_field"),
        ):
            doc.meta.get_field = lambda key, field=field: field
            self.assertEqual(set(preflight.inspect_layout(doc)["issues"].values()), {issue})

    @patch.object(preflight, "frappe")
    def test_rejects_non_administrator_before_listing_profiles(self, api):
        api.session.user = "cashier"
        api.PermissionError = PermissionError
        with self.assertRaises(PermissionError):
            preflight.layout_report()
        api.get_all.assert_not_called()

    @patch.object(preflight, "PROFILE_FLAGS", {"flag", "other", "absent"})
    @patch.object(preflight, "stored_switches", return_value={"flag": 0, "other": 1})
    @patch.object(preflight, "frappe")
    def test_retirement_checks_zero_and_disabled_profiles(self, api, stored):
        api.session.user = "Administrator"
        api.get_all.return_value = ["B"]
        api.get_doc.return_value = self.profile("B", 0)
        report = preflight.retirement_report()
        self.assertFalse(report["drop_allowed"])
        self.assertEqual(report["profiles_with_issues"], 1)
        self.assertEqual(
            report["profiles"][0]["issues"],
            {"other": "different_value", "absent": "linked_group_unavailable"},
        )
        self.assertNotIn("values", report["profiles"][0])
