"""Disposable v16 acceptance checks. Run with Bench Python from its sites directory.

All fixture writes are rolled back; a commit attempt fails the run.
"""

import argparse
import json
from unittest.mock import patch


def run(site, source_company, source_profile):
    import frappe
    from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
    from erpnext.accounts.doctype.sales_invoice.sales_invoice import make_sales_return
    from frappe.utils import add_days, nowdate

    from posawesome.posawesome.api.customers import get_customer_balance, get_customer_credit_summary
    from posawesome.posawesome.api.items import get_customer_last_sale_rate

    frappe.init(site=site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    checks = []
    baseline = {}
    try:
        if not source_company.startswith("POS "):
            raise ValueError("Use a disposable POS fixture company")
        source = frappe.get_doc("Company", source_company)
        original_profile = frappe.get_doc("POS Profile", source_profile)
        assert original_profile.company == source.name
        assert source.default_currency == "USD", "This acceptance matrix expects the USD fixture"
        baseline = {
            doctype: frappe.db.count(doctype)
            for doctype in (
                "Company",
                "Customer",
                "User",
                "Account",
                "POS Profile",
                "Sales Invoice",
                "Payment Entry",
                "GL Entry",
            )
        }
        token = frappe.generate_hash(length=6)
        with patch.object(frappe.db, "commit", side_effect=AssertionError("Fixture commits are forbidden")):
            other = frappe.get_doc(
                {
                    "doctype": "Company",
                    "company_name": f"POS Credit EUR {token}",
                    "abbr": f"CE{token[:3]}",
                    "default_currency": "EUR",
                    "country": "Germany",
                    "chart_of_accounts": "Standard",
                }
            ).insert()
            customer = frappe.get_doc(
                {
                    "doctype": "Customer",
                    "customer_name": f"POS Credit Customer {token}",
                    "customer_type": "Company",
                    "customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}, "name"),
                    "territory": frappe.db.get_value("Territory", {"is_group": 0}, "name"),
                    "credit_limits": [
                        {"company": source.name, "credit_limit": 100},
                        {"company": other.name, "credit_limit": 80},
                    ],
                }
            ).insert()
            profiles = []
            for company in (source, other):
                profile = frappe.get_doc(
                    {
                        "doctype": "POS Profile",
                        "name": f"POS Credit {company.abbr} {token}",
                        "company": company.name,
                        "currency": company.default_currency,
                        "selling_price_list": original_profile.selling_price_list,
                        "warehouse": frappe.db.get_value(
                            "Warehouse", {"company": company.name, "is_group": 0}, "name"
                        ),
                        "write_off_account": company.get("write_off_account")
                        or company.default_expense_account,
                        "write_off_cost_center": company.cost_center,
                        "payments": [{"mode_of_payment": "Cash", "default": 1}],
                        "posa_show_customer_balance": 1,
                    }
                ).insert()
                profiles.append(profile)
            item_code = "POS-STARTUP-01"
            item = frappe.get_doc("Item", item_code)
            if not any(row.uom == "Box" for row in item.uoms):
                item.append("uoms", {"uom": "Box", "conversion_factor": 2})
                item.save()
            date = nowdate()

            def sale(company, rate, *, uom=None, currency=None, days=-2, party=None):
                currency = currency or company.default_currency
                doc = frappe.get_doc(
                    {
                        "doctype": "Sales Invoice",
                        "company": company.name,
                        "customer": party or customer.name,
                        "currency": currency,
                        "conversion_rate": 1.2 if currency != company.default_currency else 1,
                        "selling_price_list": original_profile.selling_price_list,
                        "price_list_currency": "USD",
                        "plc_conversion_rate": 1,
                        "debit_to": company.default_receivable_account,
                        "posting_date": add_days(date, days),
                        "due_date": add_days(date, max(-1, days) if company.name == source.name else 7),
                        "set_posting_time": 1,
                        "update_stock": 0,
                        "items": [
                            {
                                "item_code": item_code,
                                "qty": 1,
                                "rate": rate,
                                "uom": uom or item.stock_uom,
                                "conversion_factor": 2 if uom == "Box" else 1,
                                "income_account": company.default_income_account,
                                "cost_center": company.cost_center,
                            }
                        ],
                    }
                ).insert()
                doc.submit()
                return doc

            usd = sale(source, 30)
            sale(other, 20)
            a = get_customer_credit_summary(customer.name, profiles[0].name, source.name)
            b = get_customer_credit_summary(customer.name, profiles[1].name, other.name)
            assert a["outstanding"] == {"USD": 30} and a["overdue"] == {"USD": 30}, a
            assert b["outstanding"] == {"EUR": 20} and b["overdue"] == {}, b
            assert a["available_credit"] == 70 and b["available_credit"] == 60, (a, b)
            checks.append("company/currency/overdue/credit-limit isolation")

            payment = get_payment_entry(
                "Sales Invoice",
                usd.name,
                party_amount=5,
                bank_account=source.default_cash_account,
                bank_amount=5,
            )
            payment.mode_of_payment = "Cash"
            payment.insert().submit()
            a = get_customer_credit_summary(customer.name, profiles[0].name, source.name)
            b = get_customer_credit_summary(customer.name, profiles[1].name, other.name)
            assert a["outstanding"] == {"USD": 25} and a["last_payment"]["amount"] == 5, a
            assert b["outstanding"] == {"EUR": 20} and b["last_payment"] is None, b
            assert get_customer_balance(customer.name, source.name)["balance"] == 25
            assert get_customer_balance(customer.name, other.name)["balance"] == 20
            checks.append("partial payment allocation and native balance reconciliation")

            def denied(callback):
                try:
                    callback()
                except frappe.PermissionError:
                    return
                raise AssertionError("Expected permission denial")

            denied(lambda: get_customer_credit_summary(customer.name, profiles[0].name, other.name))
            cashier = frappe.get_doc(
                {
                    "doctype": "User",
                    "email": f"pos-credit-{token}@example.com",
                    "first_name": "Credit Cashier",
                    "send_welcome_email": 0,
                    "roles": [{"role": "Accounts User"}, {"role": "Sales User"}],
                }
            ).insert()
            profiles[0].append("applicable_for_users", {"user": cashier.name})
            profiles[0].save()
            for doctype in ("Sales Invoice", "POS Profile"):
                frappe.get_doc(
                    {
                        "doctype": "User Permission",
                        "user": cashier.name,
                        "allow": "Company",
                        "for_value": source.name,
                        "apply_to_all_doctypes": 0,
                        "applicable_for": doctype,
                    }
                ).insert()
            frappe.set_user(cashier.name)
            a = get_customer_credit_summary(customer.name, profiles[0].name, source.name)
            assert a["outstanding"] == {"USD": 25} and a["available_credit"] is None, a
            denied(lambda: get_customer_credit_summary(customer.name, profiles[1].name, other.name))
            denied(lambda: get_customer_credit_summary(customer.name, profiles[0].name, other.name))
            assert get_customer_balance(customer.name, source.name)["balance"] == 25
            assert get_customer_balance(customer.name, other.name)["balance"] is None
            assert (
                get_customer_last_sale_rate(customer.name, item_code, item.stock_uom, profiles[0].name)[
                    "rate"
                ]
                == 30
            )
            denied(
                lambda: get_customer_last_sale_rate(
                    customer.name, item_code, item.stock_uom, profiles[1].name
                )
            )
            frappe.set_user("Administrator")
            checks.append("assigned ordinary cashier, restricted company and aggregate withholding")
            # Keep the acceptance credit limits above distinct from the larger history fixtures.
            customer.reload()
            for row in customer.credit_limits:
                row.credit_limit = 10000
            customer.save()

            usd_last = get_customer_last_sale_rate(customer.name, item_code, item.stock_uom, profiles[0].name)
            eur_last = get_customer_last_sale_rate(customer.name, item_code, item.stock_uom, profiles[1].name)
            assert usd_last["rate"] == 30 and usd_last["currency"] == "USD", usd_last
            assert eur_last["rate"] == 20 and eur_last["currency"] == "EUR", eur_last
            box = sale(source, 60, uom="Box", days=-1)
            cancelled = sale(source, 999, days=-1)
            cancelled.cancel()
            returned = make_sales_return(usd.name)
            returned.posting_date = date
            returned.set_posting_time = 1
            returned.insert().submit()
            assert (
                get_customer_last_sale_rate(customer.name, item_code, item.stock_uom, profiles[0].name)[
                    "invoice"
                ]
                == usd.name
            )
            assert (
                get_customer_last_sale_rate(customer.name, item_code, "Box", profiles[0].name)["invoice"]
                == box.name
            )
            assert get_customer_last_sale_rate(customer.name, item_code, "Litre", profiles[0].name) is None
            checks.append("last rate: exact UOM, return/cancellation exclusion and separate companies")
            foreign = sale(source, 15, currency="EUR", days=-1)
            latest = get_customer_last_sale_rate(customer.name, item_code, item.stock_uom, profiles[0].name)
            assert (
                latest["invoice"] == foreign.name and latest["currency"] == "EUR" and latest["rate"] == 15
            ), latest
            checks.append("last rate preserves sold currency without replacing the active selling rate")
            another = frappe.copy_doc(customer)
            another.customer_name = f"POS Other Customer {token}"
            another.credit_limits = []
            another.insert()
            sale(source, 888, days=0, party=another.name)
            assert (
                get_customer_last_sale_rate(customer.name, item_code, item.stock_uom, profiles[0].name)[
                    "invoice"
                ]
                == foreign.name
            )
            frappe.db.set_value("POS Profile", profiles[0].name, "posa_show_customer_balance", 0)
            denied(lambda: get_customer_credit_summary(customer.name, profiles[0].name, source.name))
            checks.append("other-customer history exclusion and profile-disabled credit summary")
    finally:
        frappe.set_user("Administrator")
        frappe.db.rollback()
        try:
            for doctype, count in baseline.items():
                assert frappe.db.count(doctype) == count, f"Fixture records remain in {doctype}"
        finally:
            frappe.destroy()
    print(
        json.dumps(
            {"passed": checks, "fixture_writes": "rolled back", "restored_tables": list(baseline)}, indent=2
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--allow-disposable-fixtures", action="store_true", required=True)
    parser.add_argument("--source-company", default="POS Startup Fixture")
    parser.add_argument("--source-profile", default="POS Benchmark Limited")
    args = parser.parse_args()
    run(args.site, args.source_company, args.source_profile)
