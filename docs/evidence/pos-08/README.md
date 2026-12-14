# POS-08 customer credit summary

Open **Credit summary** next to the selected customer's balance on a POS Profile with **Show Customer Balance** enabled. The dialog fetches the current snapshot on demand. It closes and discards the snapshot when the customer, company, profile or connection changes.

The server resolves the authorized POS Profile and company, checks customer read access and applies profile customer-group rules. Outstanding and overdue are permission-filtered submitted Sales Invoice balances in their party account currencies. The latest readable, submitted Receive Payment Entry shows its own currency. Available credit uses ERPNext's credit-limit and exposure functions in company currency for administrators and eligible Accounts Managers with access to the underlying documents. Other users see unavailable credit exposure.

The live v16 test uses the disposable POS-07 fixture. It opens the summary, creates a USD 11 credit sale and collects USD 1. It then checks USD 10 outstanding, no overdue invoice, and the USD 1 last payment. A separate live HTTP check confirmed company mismatch rejection. In a rolled-back ERPNext transaction, a USD 100 credit limit with zero exposure yielded USD 100 available credit. The backend unit suite verifies separate USD and EUR totals and withheld values when document permissions are missing. The frontend unit suite verifies offline behavior and stale-response rejection.

Run the live checkout check using the [POS-07 fixture settings](../pos-07/README.md).

## Earlier v16 compatibility

ERPNext 16.29 exposes `get_credit_limit` and lacks `get_credit_limit_settings`. The summary uses the settings helper when available and falls back to the earlier limit helper with open-order exposure included. A regression test covers both helper interfaces and an unconfigured limit. The 53 customer and payment-processing tests passed.

The local ERPNext 16.63 integration also ran the actual credit-limit function extracted from the ERPNext 16.29 release source with the newer settings helper removed from the module. A rolled-back USD 100 limit produced USD 100 available credit through the fallback. A full ERPNext 16.29 runtime was not installed for this check.

## Live foreign-currency and permission follow-up

In a rolled-back v16 integration transaction, a USD 30 invoice and a EUR 20 invoice at conversion rate 1.2 produced USD 54 outstanding in the customer's USD receivable account. Only the USD 30 invoice was overdue. ERPNext requires a consistent party account currency for the customer within one company. A Sales User without POS Profile read permission was rejected by the summary endpoint.


## Separate companies and ordinary cashier acceptance — 2026-12-14

The disposable Frappe 16.65 / ERPNext 16.63 Bench ran the native acceptance
[script](../../../scripts/verification/customer_credit_v16.py). It creates a
second EUR company, one shared synthetic customer and separate authorized POS
Profiles. Submitted USD 30 and EUR 20 Sales Invoices stay in their respective
summaries. Only USD 30 is overdue; credit limits USD 100 / EUR 80 yield available
credit USD 70 / EUR 60.

A native USD 5 Payment Entry reduces the USD outstanding and header balance to
25 and becomes that company's last payment. The EUR summary and native header
balance remain 20, with no last payment. An assigned Accounts User/Sales User
cashier with Company User Permissions on Sales Invoice and POS Profile can read
the authorized USD summary, sees unavailable company-wide credit exposure, and
cannot read the EUR profile or forge a mismatched company. Native balance reads
withhold the EUR amount for that cashier. Disabling the summary's profile feature
rejects the summary endpoint. Existing unit cases retain zero/unavailable,
restricted document and offline/stale-response behavior.

The matrix uses real ERPNext controllers and permissions; it does not stub them.
Commits are forbidden and fixture writes are rolled back. Company, Customer,
User, Account, POS Profile, Sales Invoice, Payment Entry and GL Entry counts are
checked against their baseline after rollback. Run only on the disposable fixture
from its Bench `sites` directory:

```sh
../env/bin/python /path/to/POS-Awesome-V15/scripts/verification/customer_credit_v16.py \
  --site pos.localhost --allow-disposable-fixtures
```

The script expects the existing `POS Startup Fixture` USD company,
`POS Benchmark Limited` profile and `POS-STARTUP-01` item. It does not operate a
merchant production site. Focused regression runs passed 53 Python customer and
payment-processing tests and 53 frontend balance/customer-sync tests.
