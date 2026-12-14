import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from posawesome.posawesome.settings import runtime


class TestLayoutResolution(unittest.TestCase):
    def setUp(self):
        field = SimpleNamespace(fieldtype="Check", is_virtual=0)
        self.profile = SimpleNamespace(name="Counter A", meta=Mock(), set=Mock())
        self.profile.meta.get_field.return_value = field
        self.values = dict.fromkeys(runtime.LAYOUT_FLAGS, 0)

    @patch.object(runtime, "frappe")
    def test_scoped_projection_preserves_zero_and_excludes_other_fields(self, api):
        api.db.get_value.return_value = {**self.values, "warehouse": "Other", "posa_new_line": 1}
        runtime.checkout_profile(self.profile)
        api.db.get_value.assert_called_once_with(
            runtime.DOCTYPE, {"pos_profile": "Counter A"}, sorted(runtime.LAYOUT_FLAGS), as_dict=True
        )
        self.profile.set.assert_any_call("posa_new_line", 1)
        self.profile.set.assert_any_call("posa_input_qty", 0)
        self.assertEqual(self.profile.set.call_count, len(runtime.LAYOUT_FLAGS))

    @patch.object(runtime, "frappe")
    def test_missing_partial_or_invalid_group_keeps_full_legacy_profile(self, api):
        for row in (None, {"posa_input_qty": 1}, {**self.values, "posa_new_line": 2}):
            api.db.get_value.return_value = row
            self.assertIs(runtime.checkout_profile(self.profile), self.profile)
        self.profile.set.assert_not_called()

    @patch.object(runtime, "frappe")
    def test_incomplete_schema_does_not_request_layout(self, api):
        api.db.exists.return_value = False
        runtime.checkout_profile(self.profile)
        api.db.exists.return_value = True
        self.profile.meta.get_field.return_value = None
        runtime.checkout_profile(self.profile)
        api.db.get_value.assert_not_called()
        self.profile.set.assert_not_called()
