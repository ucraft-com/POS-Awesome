"""Run with Bench Python from sites/ on a disposable v16 POS demo site."""

import argparse
from unittest.mock import patch


def run(site, profile):
    import frappe
    from frappe.utils import add_days, nowdate

    from posawesome.posawesome.api.invoice_pages import list_invoice_page

    frappe.init(site=site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    company = frappe.db.get_value("POS Profile", profile, "company")
    if not company or not company.startswith("POS "):
        raise ValueError("Use a disposable POS demo profile")
    prefix = "PAGING-" + frappe.generate_hash(length=8)
    today = nowdate()
    yesterday = add_days(today, -1)

    def query(**filters):
        return list_invoice_page(profile, company, search=prefix, **filters)

    try:
        with patch.object(frappe.db, "commit", side_effect=AssertionError("Fixture commits forbidden")):
            frappe.db.set_value("POS Profile", profile, "create_pos_invoice_instead_of_sales_invoice", 1)
            for i in range(83):
                doctype = "POS Invoice" if i % 2 else "Sales Invoice"
                frappe.db.bulk_insert(
                    doctype,
                    fields=[
                        "name",
                        "company",
                        "pos_profile",
                        "docstatus",
                        "customer",
                        "customer_name",
                        "posting_date",
                        "posting_time",
                        "due_date",
                        "status",
                        "is_return",
                        "grand_total",
                        "paid_amount",
                        "outstanding_amount",
                        "modified",
                        "creation",
                    ],
                    values=[
                        (
                            f"{prefix}-{i:03d}",
                            company,
                            profile,
                            1,
                            "Test",
                            "Test",
                            today,
                            f"09:{i // 60:02d}:{i % 60:02d}",
                            yesterday,
                            "Partly Paid",
                            int(i >= 81),
                            100,
                            10,
                            90,
                            today,
                            today,
                        )
                    ],
                )

            pages = [query(page=n) for n in (1, 2, 3, 999)]
            assert [page["page"] for page in pages] == [1, 2, 3, 4]
            assert all(page["count"] == 81 and page["totals"]["gross"] == 8100 for page in pages)
            assert [row.name for page in pages for row in page["rows"]] == [
                f"{prefix}-{i:03d}" for i in reversed(range(81))
            ]
            assert query(tab="returns")["count"] == 2
            assert query(to_date=yesterday)["count"] == 0
            assert query(customer="Other")["count"] == 0
            assert query(status="Paid")["count"] == 0
            assert query(tab="partial")["summary"] == dict(
                count=40, total_paid=400, total_outstanding=3600, overdue_count=40
            )
            assert (
                list_invoice_page(profile, company, search=f"{prefix}-077")["rows"][0].doctype
                == "POS Invoice"
            )
            assert list_invoice_page(profile, company, search=f"{prefix}_")["count"] == 0
            try:
                list_invoice_page(profile, company + " other")
            except frappe.PermissionError:
                pass
            else:
                raise AssertionError("Company mismatch was accepted")
    finally:
        frappe.db.rollback()
        for dt in ("POS Invoice", "Sales Invoice"):
            assert not frappe.db.exists(dt, {"name": ["like", f"{prefix}%"]})
        frappe.destroy()
    print("Invoice pages, filters, totals, company scope and rollback passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site")
    parser.add_argument("profile")
    args = parser.parse_args()
    run(args.site, args.profile)
