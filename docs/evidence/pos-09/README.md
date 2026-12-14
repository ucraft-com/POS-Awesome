# POS-09 customer last sold rate

The existing endpoint `get_customer_last_sale_rate` authorizes the POS Profile,
item and customer, then looks up submitted, non-return invoice lines for the
selected company/customer and exact UOM. The displayed reference retains the
original invoice currency and date. It does not change the current selling rate.

On the disposable Frappe 16.65 / ERPNext 16.63 Bench, the shared
[credit/history matrix](../../../scripts/verification/customer_credit_v16.py)
verified real submitted Sales Invoices:

- The same customer/item returns USD 30 for the USD company and EUR 20 for the
  separate EUR company.
- The ordinary cashier can read the assigned company's reference and is denied
  the other POS Profile through native permissions.
- A later Box sale at 60 remains separate from the stock-UOM sale at 30.
- A later submitted rate-999 invoice is cancelled and excluded.
- A native return against the original sale is submitted and excluded from the
  last sold rate.
- An unsold UOM returns no reference.
- A later EUR 15 sale in the USD company is returned as EUR 15, preserving the
  sold currency rather than silently treating it as USD.
- A newer rate-888 invoice for another customer cannot replace this customer's
  reference.

All temporary invoices, return, payment, customer, user, company and profile
writes are rolled back. The script forbids commits and checks document counts
against the original baseline. Use the command and fixture prerequisites in the
[POS-08 evidence](../pos-08/README.md).

The existing `test_items_numeric_code.py` unit case separately covers selecting
the newest eligible reference across Sales Invoice and POS Invoice. This native
matrix uses Sales Invoice; it does not claim a native POS Invoice run or a new
browser acceptance run of the rate modal. The existing modal remains an online,
read-only reference with request invalidation when customer, item, UOM or profile
changes. No rate, discount, stock, offline payload or printing logic was changed
by this verification follow-up.
