import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from posawesome.posawesome.settings.service import (
    get_registry,
    payment_choices,
    permitted_fields,
    profile_choices,
    project_value,
)


class TestSettingsProjection(unittest.TestCase):
    @patch("posawesome.posawesome.settings.service.frappe")
    def test_cash_choices_require_visible_scope_and_readable_company_accounts(self, api):
        profile = SimpleNamespace(company="A")
        key = "posa_default_source_account"
        table = {
            "id": "POS Profile.posa_allowed_source_accounts",
            "available": True,
            "value": [{"account": "Till"}],
        }
        self.assertEqual(profile_choices(key, [], profile), [])
        api.has_permission.return_value = False
        self.assertEqual(profile_choices(key, [table], profile), [])
        api.get_list.assert_not_called()
        api.has_permission.return_value = True
        profile_choices(key, [table], profile)
        self.assertEqual(
            api.get_list.call_args.kwargs["filters"],
            {"company": "A", "is_group": 0, "disabled": 0, "account_type": "Cash", "name": ["in", ["Till"]]},
        )
        profile_choices("posa_gift_card_liability_account", [], profile)
        self.assertEqual(
            api.get_list.call_args.kwargs["filters"],
            {"company": "A", "is_group": 0, "disabled": 0, "root_type": "Liability"},
        )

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

    @patch("posawesome.posawesome.settings.service.frappe")
    def test_payment_choices_respect_child_visibility_and_link_permissions(self, api):
        field = "posa_default_payment_currency"
        currency = {"id": "POS Profile.currency", "available": True, "value": "USD"}
        table = {
            "id": "POS Profile.posa_allowed_currencies",
            "available": True,
            "value": [{"currency": "EUR"}],
        }
        self.assertEqual(payment_choices(field, [currency]), [])
        self.assertEqual(payment_choices(field, [currency, table]), [])
        api.get_list.assert_not_called()
        table["value"] = [
            {"currency": "EUR", "allow_for_payments": 1},
            {"currency": "GBP", "allow_for_payments": 0},
        ]
        payment_choices(field, [currency, table])
        self.assertEqual(api.get_list.call_args.kwargs["filters"], {"enabled": 1, "name": ["in", ["EUR"]]})
        api.has_permission.return_value = False
        self.assertEqual(payment_choices(field, [currency, table]), [])
        api.get_list.assert_called_once()


class TestProfileLists(unittest.TestCase):
    @patch("posawesome.posawesome.settings.tables.frappe")
    def test_extra_or_restricted_columns_keep_list_read_only(self, api):
        from posawesome.posawesome.settings.tables import table_columns

        profile = Mock()
        profile.meta.get_field.return_value = SimpleNamespace(
            fieldtype="Table",
            options="POSA Sales Person Filter",
            depends_on=None,
            hidden=0,
            read_only=0,
            is_virtual=0,
            read_only_depends_on=None,
            set_only_once=0,
            permlevel=0,
        )
        profile.meta.get_permlevel_access.return_value = [0]
        meta = api.get_meta.return_value
        meta.fields = [SimpleNamespace(fieldname="sales_person"), SimpleNamespace(fieldname="private")]
        names = Mock()
        self.assertEqual(table_columns(profile, "posa_sales_persons", names), [])
        meta.fields.pop()
        meta.get_permitted_fieldnames.side_effect = [["sales_person"], []]
        self.assertEqual(table_columns(profile, "posa_sales_persons", names), [])
        names.assert_not_called()

    def test_rejects_duplicate_groups_unknown_formats_and_extra_properties(self):
        from posawesome.posawesome.settings.tables import valid_rows

        columns = [
            {"field": "customer_group", "type": "Link", "choices": ["A"]},
            {"field": "print_format", "type": "Link", "choices": ["POS"]},
        ]
        row = {"customer_group": "A", "print_format": "POS"}
        self.assertTrue(valid_rows(columns, [row]))
        for invalid in (
            [row, row],
            [dict(row, name="forged")],
            [dict(row, print_format="Other")],
            ["A"],
            None,
        ):
            self.assertFalse(valid_rows(columns, invalid))
