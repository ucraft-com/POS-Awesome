import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from posawesome.posawesome.settings import runtime, storage


class TestLayoutStorage(unittest.TestCase):
    def test_schema_matches_reviewed_switches(self):
        folder = Path(__file__).parents[1] / "doctype" / "pos_awesome_profile_settings"
        schema = json.loads((folder / "pos_awesome_profile_settings.json").read_text())
        fields = {df["fieldname"]: df for df in schema["fields"]}
        profile = fields.pop("pos_profile")
        self.assertEqual(profile["options"], "POS Profile")
        self.assertTrue(profile["unique"] and profile["reqd"])
        self.assertTrue(fields.pop("printing_migrated")["hidden"])
        self.assertTrue(fields.pop("catalog_migrated")["hidden"])
        self.assertTrue(fields.pop("offline_migrated")["hidden"])
        self.assertTrue(fields.pop("returns_migrated")["hidden"])
        self.assertTrue(fields.pop("sales_migrated")["hidden"])
        self.assertTrue(fields.pop("payments_migrated")["hidden"])
        self.assertTrue(fields.pop("customers_migrated")["hidden"])
        self.assertTrue(fields.pop("stock_migrated")["hidden"])
        for key, choices in runtime.SELECT_OPTIONS.items():
            self.assertEqual(tuple(fields[key]["options"].splitlines()), choices)
        self.assertEqual(set(fields), storage.PROFILE_FLAGS)
        self.assertTrue(all(df["fieldtype"] == runtime.field_type(key) for key, df in fields.items()))
        for permission in schema["permissions"]:
            for action in ("create", "write", "delete"):
                self.assertFalse(permission.get(action))

    @patch.object(storage, "frappe")
    def test_pre_migration_and_incomplete_profiles_never_write(self, api):
        api.db.exists.return_value = False
        doc = Mock()
        self.assertEqual(storage._store_layout(doc, backfill=True), "unavailable")
        api.db.exists.return_value = True
        doc.meta.get_field.return_value = None
        self.assertEqual(storage._store_layout(doc, backfill=True), "skipped")
        api.new_doc.assert_not_called()
        api.get_doc.assert_not_called()

    @patch.object(storage, "_store_layout")
    def test_unrelated_native_edit_leaves_storage_untouched(self, write):
        doc = Mock()
        doc.get.return_value = doc.get_doc_before_save.return_value.get.return_value = 0
        storage.sync_profile(doc)
        write.assert_not_called()

    @patch.object(storage, "inspect_layout")
    @patch.object(storage, "frappe")
    def test_partial_layout_never_creates_defaults_but_keeps_existing_print_group_current(self, api, inspect):
        doc = Mock()
        flags = dict.fromkeys(runtime.PRINT_FLAGS, 0)
        flags["posa_allow_print_last_invoice"] = 1
        inspect.side_effect = [
            {"issues": {"posa_new_line": "missing_field"}},
            {"issues": {}, "values": flags},
            {"issues": {"posa_search_limit": "missing_field"}},
            {"issues": {"posa_camera_scan_type": "missing_field"}},
            {"issues": {"posa_allow_credit_sale": "missing_field"}},
            {"issues": {"posa_cash_mode_of_payment": "missing_field"}},
            {"issues": {"posa_tax_inclusive": "missing_field"}},
            {"issues": {"posa_allow_return": "missing_field"}},
            {"issues": {"posa_local_storage": "missing_field"}},
        ] * 2
        api.db.get_value.return_value = None
        self.assertEqual(storage._store_layout(doc, backfill=True), "skipped")
        api.new_doc.assert_not_called()
        api.db.get_value.return_value = "existing"
        record = api.get_doc.return_value
        record.get.return_value = 0
        self.assertEqual(storage._store_layout(doc, backfill=True), "updated")
        record.update.assert_called_once_with(flags)
        record.set.assert_called_once_with("printing_migrated", 1)
