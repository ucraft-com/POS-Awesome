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
            runtime.DOCTYPE,
            {"pos_profile": "Counter A"},
            sorted(
                runtime.PROFILE_FLAGS
                | {
                    "printing_migrated",
                    "catalog_migrated",
                    "stock_migrated",
                    "customers_migrated",
                    "payments_migrated",
                    "sales_migrated",
                    "returns_migrated",
                    "offline_migrated",
                }
            ),
            as_dict=True,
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
        api.db.get_value.return_value = self.values
        runtime.checkout_profile(self.profile)
        api.db.get_value.assert_called_once()
        self.profile.set.assert_not_called()

    @patch.object(runtime, "frappe")
    def test_print_defaults_only_take_effect_after_copy(self, api):
        row = {**self.values, **dict.fromkeys(runtime.PRINT_FLAGS, 0), "printing_migrated": 0}
        api.db.get_value.return_value = row
        self.assertEqual(runtime.stored_switches(self.profile), self.values)
        row["printing_migrated"] = 1
        self.assertEqual(
            runtime.stored_switches(self.profile),
            dict.fromkeys(runtime.PRINT_FLAGS | runtime.LAYOUT_FLAGS, 0),
        )
        row["posa_open_print_in_new_tab"] = 2
        self.assertEqual(runtime.stored_switches(self.profile), self.values)

    @patch.object(runtime, "frappe")
    def test_old_schema_reads_only_layout_columns(self, api):
        api.get_meta.return_value.has_field.return_value = False
        api.db.get_value.return_value = self.values
        self.assertEqual(runtime.stored_switches(self.profile), self.values)
        self.assertEqual(api.db.get_value.call_args.args[2], sorted(runtime.LAYOUT_FLAGS))

    @patch.object(runtime, "frappe")
    def test_catalog_requires_complete_migrated_group_and_preserves_zero(self, api):
        self.profile.meta.get_field.side_effect = lambda key: SimpleNamespace(
            fieldtype=runtime.field_type(key), is_virtual=0
        )
        catalog = dict.fromkeys(runtime.CATALOG_FIELDS, 0)
        catalog["posa_hot_catalog_limit"] = 5000
        row = {**self.values, **catalog, "catalog_migrated": 0}
        api.db.get_value.return_value = row
        self.assertEqual(runtime.stored_switches(self.profile), self.values)
        row["catalog_migrated"] = 1
        self.assertEqual(runtime.stored_switches(self.profile), {**self.values, **catalog})
        for value in (True, -1, None, 0.5, 2147483648):
            row["posa_search_limit"] = value
            self.assertEqual(runtime.stored_switches(self.profile), self.values)

    @patch.object(runtime, "frappe")
    def test_stock_migration_and_scan_type_validation(self, api):
        self.profile.meta.get_field.side_effect = lambda key: SimpleNamespace(
            fieldtype=runtime.field_type(key), is_virtual=0, options="QR Code\nBarcode\nBoth"
        )
        stock = dict.fromkeys(runtime.STOCK_FIELDS, 0)
        stock[runtime.SCAN_TYPE] = "QR Code"
        row = {**stock, "stock_migrated": 0}
        api.db.get_value.return_value = row
        self.assertEqual(runtime.stored_switches(self.profile), {})
        row["stock_migrated"] = 1
        self.assertEqual(runtime.stored_switches(self.profile), stock)
        for value in (1, "", None, "Other", ["Both"]):
            row[runtime.SCAN_TYPE] = value
            self.assertEqual(runtime.stored_switches(self.profile), {})

    @patch.object(runtime, "frappe")
    def test_customer_permissions_fall_back_together_on_drift(self, api):
        customer = dict.fromkeys(runtime.CUSTOMER_FIELDS, 0)
        row = {**customer, "customers_migrated": 0}
        api.db.get_value.return_value = row
        self.assertEqual(runtime.stored_switches(self.profile), {})
        row["customers_migrated"] = 1
        self.assertEqual(runtime.stored_switches(self.profile), customer)
        self.profile.get = customer.get
        row["posa_allow_credit_sale"] = 1
        runtime.checkout_profile(self.profile)
        self.profile.set.assert_not_called()
        row["posa_show_customer_balance"] = None
        self.assertEqual(runtime.stored_switches(self.profile), {})

    @patch.object(runtime, "frappe")
    def test_payment_links_may_be_unset_but_missing_columns_and_drift_keep_native_policy(self, api):
        self.profile.meta.get_field.side_effect = lambda key: SimpleNamespace(
            fieldtype=runtime.field_type(key), is_virtual=0, options=runtime.LINK_FIELDS.get(key)
        )
        payment = dict.fromkeys(runtime.PAYMENT_FIELDS, 0)
        payment.update(dict.fromkeys(runtime.LINK_FIELDS))
        row = {**payment, "payments_migrated": 0}
        api.db.get_value.return_value = row
        self.assertEqual(runtime.stored_switches(self.profile), {})
        row["payments_migrated"] = 1
        self.assertEqual(runtime.stored_switches(self.profile), payment)
        self.profile.get = payment.get
        row["posa_allow_manual_payment_exchange_rate"] = 1
        runtime.checkout_profile(self.profile)
        self.profile.set.assert_not_called()
        del row["posa_default_payment_currency"]
        self.assertEqual(runtime.stored_switches(self.profile), {})

    def test_sales_limits_and_policy_choices(self):
        discount, margin = "posa_max_discount_allowed", "posa_minimum_margin_percentage"
        for value in (-1, "1", True, 0.0000000001, float("inf"), float("nan"), 10**12):
            self.assertFalse(runtime.valid_edit(discount, value))
            self.assertFalse(runtime.valid_edit(margin, value))
        for value in (0, 2.125, 100):
            self.assertTrue(runtime.valid_edit(discount, value))
        self.assertFalse(runtime.valid_edit(discount, 100.01))
        self.assertTrue(runtime.valid_edit(margin, 125.125))
        self.assertTrue(runtime.valid_value(discount, 125))
        self.assertFalse(runtime.valid_edit("posa_missing_cost_action", "Warning Only"))
        self.assertTrue(runtime.valid_edit("posa_below_cost_action", "Warning Only"))

    @patch.object(runtime, "frappe")
    def test_returns_migration_preserves_same_day_and_native_permissions(self, api):
        self.profile.meta.get_field.side_effect = lambda key: SimpleNamespace(
            fieldtype=runtime.field_type(key), is_virtual=0
        )
        native = dict.fromkeys(runtime.RETURN_FIELDS, 0)
        native["posa_enable_return_validity"] = 1
        self.profile.get = native.get
        row = {**native, "returns_migrated": 0}
        api.db.get_value.return_value = row
        self.assertEqual(runtime.stored_switches(self.profile), {})
        row["returns_migrated"] = 1
        self.assertEqual(runtime.stored_switches(self.profile), native)
        row["posa_allow_return_without_invoice"] = 1
        runtime.checkout_profile(self.profile)
        self.profile.set.assert_not_called()

    @patch.object(runtime, "frappe")
    def test_offline_permissions_require_a_complete_matching_group(self, api):
        self.profile.meta.get_field.side_effect = lambda key: SimpleNamespace(
            fieldtype=runtime.field_type(key), is_virtual=0, options="Warn\nBlock"
        )
        native = dict.fromkeys(runtime.OFFLINE_FIELDS, 0)
        native.update(posa_offline_cashier_access_hours=24, posa_offline_stale_cache_action="Block")
        self.profile.get = native.get
        row = {**native, "offline_migrated": 0}
        api.db.get_value.return_value = row
        self.assertEqual(runtime.stored_switches(self.profile), {})
        row["offline_migrated"] = 1
        self.assertEqual(runtime.stored_switches(self.profile), native)
        row["posa_allow_offline_customer_credit"] = 1
        runtime.checkout_profile(self.profile)
        self.profile.set.assert_not_called()
        for hours in (0, 169, 1.5, True):
            row["posa_offline_cashier_access_hours"] = hours
            self.assertEqual(runtime.stored_switches(self.profile), {})
        for hours in (1, 168):
            self.assertTrue(runtime.valid_edit("posa_offline_cashier_access_hours", hours))
