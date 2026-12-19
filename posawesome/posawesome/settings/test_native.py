import unittest
from unittest.mock import Mock, patch

import frappe

from posawesome.posawesome.settings import native


class NativeSettingsTests(unittest.TestCase):
    def setUp(self):
        translator = patch.object(native, "_", side_effect=str)
        translator.start()
        self.addCleanup(translator.stop)
        self.profile = frappe._dict(company="Demo", update_stock=1, meta=Mock())
        self.field = frappe._dict(fieldtype="Link", options="Warehouse", depends_on="update_stock", reqd=1)
        self.profile.meta.get_field.return_value = self.field
        self.names = Mock(return_value=["Store"])

    def expose(self, shift=False, allowed=True):
        row = dict(field="warehouse", label="Warehouse", read_only=True, value="Store")
        native.expose_native(self.profile, row, {"warehouse"} if allowed else set(), shift, self.names)
        return row

    def test_warehouse_choices(self):
        row = self.expose()
        self.names.assert_called_once_with("Warehouse", {"company": "Demo", "disabled": 0, "is_group": 0})
        self.assertFalse(row["read_only"])
        self.assertTrue(native.valid_native(row, "Store"))
        for value in ("", "Other", None):
            self.assertFalse(native.valid_native(row, value))

    def test_locks_precede_choice_loading(self):
        self.assertTrue(self.expose(shift=True)["read_only"])
        self.assertTrue(self.expose(allowed=False)["read_only"])
        self.profile.update_stock = 0
        self.assertTrue(self.expose()["read_only"])
        self.profile.update_stock = 1
        self.field.fieldtype = "Data"
        self.assertTrue(self.expose()["read_only"])
        self.names.assert_not_called()

    def test_missing_choice_explains_lock(self):
        self.names.return_value = ["Other"]
        row = self.expose()
        self.assertTrue(row["read_only"])
        self.assertTrue(row["reason"])

    def test_scalar_types(self):
        for key, valid, invalid in [
            ("allow_rate_change", 0, [True, 1.0, 2, "0"]),
            ("apply_discount_on", "Net Total", ["", "Other"]),
            ("write_off_limit", 0.25, [-1, True, 1e12, 1e-10]),
        ]:
            row = dict(field=native.PREFIX + key)
            self.assertTrue(native.valid_native(row, valid))
            for value in invalid:
                self.assertFalse(native.valid_native(row, value))
