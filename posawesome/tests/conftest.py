"""Session-wide setup for the POS-Awesome v16 compatibility suite.

Run from the bench sites directory, e.g.:

    cd /home/frappe/frappe-bench/sites
    python -m pytest /home/frappe/frappe-bench/apps/posawesome/posawesome/tests \
        --ds=frappe -q

The suite exercises the real POS-Awesome code paths (the reimplemented
``set_batch_nos`` / ``set_batch_nos_for_bundels`` and the end-to-end
``submit_invoice`` flow) against the live v16 bench to confirm v16
compatibility.
"""

import os

import frappe


def pytest_configure(config):
    if not getattr(frappe.local, "site", None):
        os.environ.setdefault("FRAPPE_SITE", "frappe.localhost")
        frappe.init(site="frappe.localhost", sites_path=".")
        frappe.connect()
