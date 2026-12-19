# POS-05 offline invoice replay

Status is **In review** in [draft PR #3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168).

## Committed response lost

The disposable Frappe 16.65.0 and ERPNext 16.63.0 Bench used the synthetic Counter Grid fixture and a USD 11 cash sale. Playwright let the live submit request complete on ERPNext and then dropped its response before Chromium received it. It held automatic outbox traffic while checking that the browser had a durable invoice intent for the original request ID.

Two concurrent outbox requests for that identity both acknowledged the same submitted Sales Invoice. ERPNext retained one submitted invoice for the request ID. Posting date, posting time, grand total and paid amount matched the original committed invoice. The test canceled the fixture invoice.

To reproduce, use the disposable Counter Grid fixture and authentication settings in the [POS-01 evidence](../pos-01/README.md). Set `POSA_COUNTER_GRID_REPLAY_E2E=1` as an additional opt-in and run from `frontend`:

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'outbox replays' --workers=1
```

## Concurrent replay from separate sessions

The response-loss test also ran with two separate browser contexts and independently authenticated Frappe sessions for the same authorized fixture account. Both sessions sent the original outbox payload concurrently and acknowledged the same submitted invoice.

Before retry, the invoice had one Stock Ledger Entry for the item with the expected outbound quantity, and one GL Entry for its cash account with the expected base paid amount. The stock rows and all active GL rows for that invoice matched before and after retry. The test canceled the fixture invoice after the checks.

To include this case in the response-loss command above, set `POSA_COUNTER_GRID_REPLAY_USER` and `POSA_COUNTER_GRID_REPLAY_PASSWORD` to a disposable account authorized to replay that fixture invoice. The primary fixture session must also be able to read Stock Ledger Entry and GL Entry.

## Offline sale across a Chromium restart

On the same live v16 fixture, the cashier submitted a cash sale while Chromium was offline. The POS confirmed the offline save and stored the invoice intent in IndexedDB. The test closed Chromium and reopened the same browser profile. Before releasing the outbox request on reconnect, it checked that the original request ID and posting timestamp were still queued.

ERPNext submitted exactly one Sales Invoice for that request ID. The invoice posting date, posting time, grand total and paid amount matched the queued sale. The POS removed the acknowledged write from its queue. The test canceled the fixture invoice.

Use the disposable Counter Grid fixture and authentication settings in the [POS-01 evidence](../pos-01/README.md), including an online cashier user with a PIN. Set `POSA_COUNTER_GRID_RESTART_E2E=1` as an additional opt-in and run from `frontend`:

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'survives a Chromium' --workers=1
```

## Stock and customer credit conflicts

The stock scenario queues a cash sale offline, then submits a Material Issue from an online browser to exhaust the item's stock in the configured warehouse. The credit scenario queues an unpaid credit sale and lowers the fixture customer's company credit limit before reconnecting. Both scenarios exercise ERPNext's live validation and check that Invoice Sync retains the original request ID, shows the rejection reason, and still offers Retry. ERPNext had no submitted Sales Invoice for either request ID. Background replay leaves the validation message on the queue row. The stock message shows the item, warehouse, and quantities, and the credit message shows the ERPNext credit-limit reason.

Use a disposable Counter Grid fixture with a stocked item in a single warehouse, profile expense account and cost center, a fixture customer, and an administrative test session that can submit and cancel Stock Entries and update customer credit limits. The test restores the credit settings and reverses the Material Issue. Set `POSA_COUNTER_GRID_CONFLICT_E2E=1` in addition to the normal fixture settings and run from `frontend`:

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'conflict in Invoice Sync' --workers=1
```
