# POS-12 partial purchase receiving

Purchase Management shows the ordered, received and remaining quantities together. A receipt keeps explicit zero-quantity rows out of the document and binds line-specific quantities to their Purchase Order line. Receiving and order submission use the authorized server-side POS Profile settings. Management creates a payment through its explicit Payment action.

The disposable Frappe 16.65.0 and ERPNext 16.63.0 integration exercised the purchase management endpoint for an order of five boxes at twelve stock units per box. Two receipts submitted for two and three boxes. Stock increased by 24 and then 60 units from baseline. Canceling the second receipt restored the purchase order to two boxes received and stock to 24 units above baseline. The test also verified that a profile with receiving disabled rejects the receipt action. No Purchase Invoice or Payment Entry was created by receipt-only actions. The fixture transaction was rolled back.

The purchase unit suite covers supplier-specific last buying rate, a skipped zero-quantity line, and repeated item codes on different order lines.

```sh
python3 -m unittest posawesome.posawesome.api.test_purchase_orders
```

Chromium also opened the Purchase Management details for a disposable order of five units with two already received. It verified Ordered 5, Received 2 and Pending Receipt 3, and the Receive dialog defaulted to three. The browser fixture receipt and order were canceled and the original settings restored.

For the browser check, provide the fixture order in `POSA_E2E_PARTIAL_PURCHASE_ORDER` with the [Counter Grid fixture settings](../pos-01/README.md).

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'partial receipt quantities' --workers=1
```
