import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from posawesome.posawesome.settings.service import get_registry, permitted_fields, project_value


class TestSettingsProjection(unittest.TestCase):
    def test_child_rows_do_not_expose_passwords_hidden_or_restricted_fields(self):
        fields = [
            SimpleNamespace(fieldname="mode", fieldtype="Link", hidden=0),
            SimpleNamespace(fieldname="secret", fieldtype="Password", hidden=0),
            SimpleNamespace(fieldname="hidden", fieldtype="Data", hidden=1),
            SimpleNamespace(fieldname="restricted", fieldtype="Data", hidden=0),
        ]
        child = SimpleNamespace(
            meta=SimpleNamespace(
                fields=fields,
                get_permitted_fieldnames=Mock(return_value=["mode", "secret", "hidden"]),
            ),
            get=lambda key: {
                "mode": "Cash",
                "secret": "private",
                "hidden": "private",
                "restricted": "private",
            }[key],
        )
        doc = SimpleNamespace(doctype="POS Profile", get=lambda key: [child])
        df = SimpleNamespace(fieldname="payments", fieldtype="Table")
        self.assertEqual(project_value(doc, df), [{"mode": "Cash"}])
        child.meta.get_permitted_fieldnames.assert_called_once_with(
            parenttype="POS Profile", with_virtual_fields=False
        )

    def test_scalar_values_preserve_false_zero_and_null(self):
        for value in (False, 0, "", None):
            doc = SimpleNamespace(get=lambda key: value)
            self.assertIs(project_value(doc, SimpleNamespace(fieldname="x", fieldtype="Check")), value)

    def test_permission_projection_excludes_virtual_fields(self):
        meta = SimpleNamespace(get_permitted_fieldnames=Mock(return_value=["x"]))
        self.assertEqual(permitted_fields(SimpleNamespace(meta=meta)), {"x"})
        meta.get_permitted_fieldnames.assert_called_once_with(with_virtual_fields=False)

    def test_registry_has_unique_ids_and_excludes_transactions_and_operations(self):
        rows = get_registry()["fields"]
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        self.assertFalse(any(row["source_doctype"] in {"Sales Invoice", "POS Invoice"} for row in rows))
        self.assertFalse(any(row["id"].startswith(("Action.", "Preference.")) for row in rows))
