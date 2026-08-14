"""POS-Awesome v16 compatibility tests.

These run against the live v16 bench and verify that the reimplemented
batch-selection helpers and the real POS submit path work on ERPNext v16
(where ``set_batch_nos`` was removed in favour of Serial and Batch Bundles).
"""

import json

import frappe
import pytest

from posawesome.posawesome.api import posapp

PREFIX = "posv16_"
BATCH_ITEM = "BEAU-011"
BATCH_WAREHOUSE = "Finished Goods - A"
BATCH_NO = "3C491C7"
COMPANY = "Albanna"

_tracked = []


def _track(doctype, name):
    _tracked.append((doctype, name))


def _cleanup():
    for doctype, name in reversed(_tracked):
        try:
            if not frappe.db.exists(doctype, name):
                continue
            doc = frappe.get_doc(doctype, name)
            if doc.docstatus == 1:
                doc.cancel()
            frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
        except Exception:
            pass
    _tracked.clear()


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    _cleanup()


def _company_currency():
    return frappe.get_value("Company", COMPANY, "default_currency")


def _make_customer():
    name = f"{PREFIX}CUST"
    if not frappe.db.exists("Customer", name):
        cust = frappe.get_doc(
            {
                "doctype": "Customer",
                "customer_name": name,
                "naming_series": "CUST-.YYYY.-",
            }
        ).insert(ignore_permissions=True)
        _track("Customer", name)
    return name


def _make_pos_profile():
    name = f"{PREFIX}PROFILE"
    if not frappe.db.exists("POS Profile", name):
        pp = frappe.get_doc(
            {
                "doctype": "POS Profile",
                "name": name,
                "pos_profile": name,
                "company": COMPANY,
                "currency": _company_currency(),
                "write_off_account": frappe.get_value(
                    "Company", COMPANY, "default_expense_account"
                ),
                "warehouse": BATCH_WAREHOUSE,
                "write_off_cost_center": frappe.get_value(
                    "Company", COMPANY, "cost_center"
                ),
                "posa_auto_set_batch": 1,
                "payments": [
                    {"mode_of_payment": "Cash", "default": 1}
                ],
            }
        ).insert(ignore_permissions=True)
        _track("POS Profile", name)
    return name


def _make_draft_si(customer, pos_profile=None, item_code=BATCH_ITEM, warehouse=BATCH_WAREHOUSE, qty=1):
    doc = {
        "doctype": "Sales Invoice",
        "company": COMPANY,
        "customer": customer,
        "is_pos": 1,
        "update_stock": 0,
        "items": [
            {"item_code": item_code, "qty": qty, "warehouse": warehouse}
        ],
    }
    if pos_profile:
        doc["pos_profile"] = pos_profile
    si = frappe.get_doc(doc)
    si.insert(ignore_permissions=True)
    _track("Sales Invoice", si.name)
    return si


def test_set_batch_nos_picks_batch():
    """The reimplemented ``set_batch_nos`` must auto-select a real batch."""
    customer = _make_customer()
    si = _make_draft_si(customer)

    posapp.set_batch_nos(si, "warehouse", throw=True)

    assert si.items[0].batch_no == BATCH_NO, si.items[0].batch_no
    si.save(ignore_permissions=True)
    reloaded = frappe.get_doc("Sales Invoice", si.name)
    assert reloaded.items[0].batch_no == BATCH_NO


def test_set_batch_nos_throws_when_empty():
    """With throw=True and no available stock, it must raise, not silently pass."""
    customer = _make_customer()
    # Request far more than the 10 units available -> no batch qualifies.
    si = _make_draft_si(customer, qty=99999)

    with pytest.raises(frappe.exceptions.ValidationError):
        posapp.set_batch_nos(si, "warehouse", throw=True)


def test_submit_invoice_with_batch():
    """End-to-end: the real POS ``submit_invoice`` path selects a batch and submits."""
    profile = _make_pos_profile()
    customer = _make_customer()
    si = _make_draft_si(customer, profile)

    data = json.dumps(
        {
            "doctype": "Sales Invoice",
            "company": COMPANY,
            "customer": customer,
            "pos_profile": profile,
            "is_pos": 1,
            "items": [
                {
                    "item_code": BATCH_ITEM,
                    "qty": 1,
                    "rate": 100.0,
                    "warehouse": BATCH_WAREHOUSE,
                }
            ],
        }
    )
    invoice_doc = posapp.update_invoice(data)
    invoice_json = json.dumps({"name": invoice_doc.name})

    result = posapp.submit_invoice(invoice_json, data)

    assert result.get("status") == 1, result
    submitted = frappe.get_doc("Sales Invoice", invoice_doc.name)
    assert submitted.docstatus == 1
    assert submitted.items[0].batch_no == BATCH_NO
