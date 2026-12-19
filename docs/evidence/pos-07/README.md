# POS-07 credit sale and collections

The disposable v16 Counter Grid fixture uses a stock item, an authorized cashier, a Sales Invoice profile and Cash. The live test enables credit sales and POS Awesome collections temporarily, selects the seven-day due-date preset and checks the submitted invoice's due date, receivable account and original outstanding amount. The picker now uses the stored ISO date as its model and displays day-month-year to the cashier.

On Frappe 16.65.0 and ERPNext 16.63.0, the Chromium run verified a USD 11 sale and a seven-day due date. The collections test opens the invoice from **Invoice Management → Unpaid → Add payment to invoice**. It collects USD 1 first, then collects the remaining balance. Both Payment Entries were submitted and allocated to that invoice. Outstanding fell from USD 11 to USD 10 and then to USD 0. It cancels the fixture Payment Entries before canceling the invoice and restores the original profile settings.

Use the disposable Counter Grid fixture and authentication from the [POS-01 evidence](../pos-01/README.md). Set `POSA_COUNTER_GRID_COLLECTION_E2E=1`, then run from `frontend`:

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'collects a credit sale' --workers=1
```

The POS-05 [credit-limit case](../pos-05/README.md) covers a rejection during offline replay. The payment-processing unit suite covers denied profile access, a mismatched company and cross-scope invoice references. The live test also resubmits the collection with fresh request IDs, first with a mismatched company and then while the cashier terminal is locked. ERPNext returns HTTP 403 with the corresponding reason for each request. Both requests leave Payment Entry count at zero for their request ID and the original invoice outstanding at USD 10. After PIN verification, the authorized final USD 10 payment clears the balance.
