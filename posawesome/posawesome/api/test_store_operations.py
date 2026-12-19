import unittest
from unittest.mock import MagicMock, patch

from posawesome.posawesome.api import dashboard


class TestStoreOperations(unittest.TestCase):
    def test_reorder_net_of_inbound_separately_for_each_warehouse(self):
        bins = [
            dict(item_code="Tea", warehouse="West", actual_qty=2, inbound_qty=3, stock_uom="Kg"),
            dict(item_code="Tea", warehouse="East", actual_qty=1, inbound_qty=9, stock_uom="Kg"),
        ]
        with (
            patch.object(dashboard.frappe, "db", MagicMock()) as db,
            patch.object(dashboard.frappe, "get_all", return_value=[]),
            patch.object(dashboard, "_collect_item_totals", return_value={}) as sales,
        ):
            db.sql.return_value = bins
            result = dashboard._collect_reorder_purchase_suggestions(
                ["Shop"], "Demo", ["West", "East"], 10, "2026-06-01", "2026-06-30"
            )
            self.assertEqual(db.sql.call_args.args[1], ("Demo", "West", "East"))
            self.assertIn("wh.company = %s", db.sql.call_args.args[0])
            self.assertIn("bin.ordered_qty", db.sql.call_args.args[0])
            self.assertTrue(sales.call_args.kwargs["by_warehouse"])
            self.assertEqual(result["summary"]["suggestion_count"], 1)
            row = result["suggestions"][0]
            self.assertEqual((row["warehouse"], row["suggested_qty"]), ("West", 5))

    def test_empty_or_denied_scope_returns_no_actions(self):
        with (
            patch.object(dashboard, "_iter_invoice_sources", return_value=dashboard.INVOICE_SOURCES),
            patch.object(dashboard.frappe, "has_permission", return_value=False),
            patch.object(dashboard.frappe, "db", MagicMock()) as db,
        ):
            for profiles in ([], ["Shop"]):
                data = dashboard._owner_actions(profiles, "Demo", "2026-06-01", "2026-06-30")
                self.assertFalse(any(data.values()))
            db.sql.assert_not_called()
