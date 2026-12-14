import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from posawesome.posawesome.settings import storage


class TestLayoutStorage(unittest.TestCase):
    def test_schema_matches_reviewed_switches(self):
        folder = Path(__file__).parents[1] / "doctype" / "pos_awesome_profile_settings"
        schema = json.loads((folder / "pos_awesome_profile_settings.json").read_text())
        fields = {df["fieldname"]: df for df in schema["fields"]}
        profile = fields.pop("pos_profile")
        self.assertEqual(profile["options"], "POS Profile")
        self.assertTrue(profile["unique"] and profile["reqd"])
        self.assertEqual(set(fields), storage.LAYOUT_FLAGS)
        self.assertTrue(all(df["fieldtype"] == "Check" for df in fields.values()))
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
