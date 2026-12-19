# POS Awesome local audit — completed 2026-11-30

Checked commit: `dc475e0bc7ada52cbde9bbac8a948a6f35f588c6` on `codex/pr-3167-without-rebranding`. Evidence began on 2026-11-25; interrupted UI checks and diagnostic probes were completed on 2026-11-30. The repository application code remained unchanged.

## Summary

The local inventory and available checks are complete. This is **not a claim that every feature works end to end**. Live ERPNext/Frappe work was explicitly excluded by the user.

- Inventory: 831 tracked source/configuration records (including Python tests), 154 Vue components, 13 route entries / 10 unique route components, 32 DocTypes, 2 Desk pages, 1 Frappe report, 188 whitelisted function definitions, 138 fixture-defined POS Profile custom settings, and 60 feature areas.
- All 154 Vue scripts/templates compiled separately; all 290 Python files parsed; JSON definitions parsed; static relative/alias import resolution found no missing targets.
- Frontend ESLint: **748 files, 0 errors, 0 warnings**. Production build / TypeScript / Chrome 109 CSS audit passed.
- Full Vitest run: **255 test files, 1,365 assertions: 1,361 passed and 4 failed**. The same four failures reproduced in a focused rerun. Twelve diagnostic tests pass after correcting test context/observation; committed tests were not edited.
- Python: **69 modules inspected**, 48 non-empty modules clean, 14 modules blocked/partially blocked by local dependencies/mocks, 6 empty modules, 1 module with an outdated assertion. Excluding 12 unittest import-error placeholders: **381 real cases: 377 passed, 1 assertion failure, 2 fixture errors, 1 skipped**. A missing-requests import failure has zero executed cases.
- Every Vue component was attempted once: **112 mounted with content, 41 empty/hidden, 1 failed in a reproducible initial-open condition**. Every non-redirect route was also attempted in 390px light/LTR and 1366px dark/RTL: **20 mounted with content, 2 closing-route attempts were empty/hidden**.
- Local offline-navigation service-worker E2E passed (1 test). Retail interaction/resizing matrix passed at five widths. Root build/form tests passed (5 tests). Electron packaging configuration smoke passed; no packaged native app was installed/run.

## Findings

### F01 — Offline invoice dialog cannot start open

**P2: Confirmed local component defect.**

The immediate watcher calls loadInvoices() when modelValue is true before let loadVersion = 0 is initialized (line 398). Reproduced as ReferenceError with the real Vue component. This is an initial-open edge case; opening an already-mounted dialog later is not the same failing condition.

Source: `frontend/src/posapp/components/OfflineInvoices.vue`:348.

Next action: Initialize the load counter before the immediate watcher and add an initial-open regression test.

### F02 — Customer scope/browser fixture and New Item event observer

**Test maintenance: Four original frontend assertions remain failing.**

Three customer-search assertions run without browser storage and a matching posa_customers_profile_scope. One ItemHeader test uses wrapper.emitted() under the production Vue test configuration. Copies with jsdom + matching scope and an explicit onOpenNewItem listener pass all 12 tests. These probes did not modify production files or the committed tests.

Source: `frontend/tests/customersStore.spec.ts`.

Next action: Align committed test fixtures/observers in a separate change; do not remove the customer scope isolation guard.

### F03 — Gift-card migration registration test expects obsolete hook registration

**Test maintenance: One backend assertion is outdated.**

The assertion requires the redemption patch in hooks.py. The migration is present in patches.txt line 18 and hooks.py documents that one-shot migrations should not also run on every migrate. Local failure does not establish a missing migration.

Source: `posawesome/posawesome/api/test_gift_card_invoice_fields.py`:23.

Next action: Update the test to assert the current one-shot registration contract, then verify on a bench when available.

### F04 — Payment view exceeds isolated viewport by 12px

**Needs context confirmation: Mocked layout observation.**

The isolated /payments view measured 402px at a 390px viewport and 1378px at 1366px. Other standalone row sections also show their Vuetify gutter outside a missing parent container. Confirm in the complete shell before calling this a production layout defect.

Source: `frontend/src/posapp/components/pos/shell/PayView.vue`.

Next action: Check PayView gutter containment in the full application shell.

### F05 — Backend environment and dormant UI states

**Coverage limit: Environment / fixture limited.**

14 Python test modules are blocked or partially blocked by missing Frappe/requests or incomplete Frappe mocks; 6 modules contain zero test cases. 41 component mounts and both closing-route mounts rendered empty/hidden. Mock mounting is not complete workflow, permission, device, print or server verification.

Source: `docs/audits/local-full-2026-11-30-inventory.json`.

Next action: Use a dedicated test bench and explicit dialog/role/data fixtures for these gaps; live work remains excluded by user instruction.

## Feature-by-feature evidence

The following groups enumerate business/UI areas. Test names are matched by area; tests may appear in several groups. These are evidence links, not coverage percentages or a declaration that every workflow branch passed.

1. **Startup assets and chunk recovery** — Local automated evidence; workflow not exhaustively verified. Frontend: 20 passing / 0 failing assertions across 3 files; Python: 0 associated modules. Full file links are in the inventory JSON.
2. **Routes and navigation** — Local automated evidence; workflow not exhaustively verified. Frontend: 5 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
3. **POS Profile configuration** — Static/configuration evidence only. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 0 associated modules. Full file links are in the inventory JSON.
4. **First-use cashier PIN** — Static/configuration evidence only. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 0 associated modules. Full file links are in the inventory JSON.
5. **Online cashier switching** — Local automated evidence; workflow not exhaustively verified. Frontend: 2 passing / 0 failing assertions across 1 files; Python: 2 associated modules. Full file links are in the inventory JSON.
6. **Offline cashier grants** — Local automated evidence; workflow not exhaustively verified. Frontend: 4 passing / 0 failing assertions across 1 files; Python: 1 associated modules. Full file links are in the inventory JSON.
7. **Opening shift** — Local automated evidence; workflow not exhaustively verified. Frontend: 4 passing / 0 failing assertions across 1 files; Python: 1 associated modules. Full file links are in the inventory JSON.
8. **Closing shift** — Local automated evidence; workflow not exhaustively verified. Frontend: 1 passing / 0 failing assertions across 1 files; Python: 3 associated modules. Full file links are in the inventory JSON.
9. **Item search and category filters** — Local automated evidence; workflow not exhaustively verified. Frontend: 8 passing / 1 failing assertions across 3 files; Python: 0 associated modules. Full file links are in the inventory JSON.
10. **Scale and barcode parsing** — Local automated evidence; workflow not exhaustively verified. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 1 associated modules. Full file links are in the inventory JSON.
11. **Camera scanning** — Local automated evidence; workflow not exhaustively verified. Frontend: 3 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
12. **New Item and quick edit** — Local automated evidence; workflow not exhaustively verified. Frontend: 10 passing / 1 failing assertions across 4 files; Python: 1 associated modules. Full file links are in the inventory JSON.
13. **Warehouse and stock checks** — Local automated evidence; workflow not exhaustively verified. Frontend: 22 passing / 0 failing assertions across 6 files; Python: 1 associated modules. Full file links are in the inventory JSON.
14. **Batch and serial allocation** — Local automated evidence; workflow not exhaustively verified. Frontend: 45 passing / 0 failing assertions across 8 files; Python: 1 associated modules. Full file links are in the inventory JSON.
15. **Bundles and packed items** — Local automated evidence; workflow not exhaustively verified. Frontend: 6 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
16. **Cart rows and quantity** — Local automated evidence; workflow not exhaustively verified. Frontend: 44 passing / 0 failing assertions across 4 files; Python: 0 associated modules. Full file links are in the inventory JSON.
17. **UOM conversion** — Static/configuration evidence only. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 0 associated modules. Full file links are in the inventory JSON.
18. **Selling rate and price-list resolution** — Local automated evidence; workflow not exhaustively verified. Frontend: 27 passing / 0 failing assertions across 2 files; Python: 2 associated modules. Full file links are in the inventory JSON.
19. **Pricing rules** — Local automated evidence; workflow not exhaustively verified. Frontend: 27 passing / 0 failing assertions across 2 files; Python: 2 associated modules. Full file links are in the inventory JSON.
20. **Line discounts** — Local automated evidence; workflow not exhaustively verified. Frontend: 2 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
21. **Invoice additional discount** — Local automated evidence; workflow not exhaustively verified. Frontend: 4 passing / 0 failing assertions across 2 files; Python: 0 associated modules. Full file links are in the inventory JSON.
22. **Taxes and charges** — Local automated evidence; workflow not exhaustively verified. Frontend: 2 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
23. **Multi-currency and exchange rates** — Local automated evidence; workflow not exhaustively verified. Frontend: 7 passing / 0 failing assertions across 3 files; Python: 1 associated modules. Full file links are in the inventory JSON.
24. **Customer search/add/edit** — Local automated evidence; workflow not exhaustively verified. Frontend: 70 passing / 3 failing assertions across 7 files; Python: 3 associated modules. Full file links are in the inventory JSON.
25. **Customer balance and credit limits** — Local automated evidence; workflow not exhaustively verified. Frontend: 38 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
26. **Stored value and customer credit** — Local automated evidence; workflow not exhaustively verified. Frontend: 4 passing / 0 failing assertions across 1 files; Python: 1 associated modules. Full file links are in the inventory JSON.
27. **Loyalty points** — Local automated evidence; workflow not exhaustively verified. Frontend: 1 passing / 0 failing assertions across 1 files; Python: 1 associated modules. Full file links are in the inventory JSON.
28. **Gift cards and redemptions** — Local automated evidence; workflow not exhaustively verified. Frontend: 6 passing / 0 failing assertions across 2 files; Python: 4 associated modules. Full file links are in the inventory JSON.
29. **Offers and coupons** — Local automated evidence; workflow not exhaustively verified. Frontend: 2 passing / 0 failing assertions across 2 files; Python: 2 associated modules. Full file links are in the inventory JSON.
30. **Sale payment and split tender** — Local automated evidence; workflow not exhaustively verified. Frontend: 131 passing / 0 failing assertions across 22 files; Python: 6 associated modules. Full file links are in the inventory JSON.
31. **Receive/Pay payment-entry page** — Local automated evidence; workflow not exhaustively verified. Frontend: 5 passing / 0 failing assertions across 1 files; Python: 1 associated modules. Full file links are in the inventory JSON.
32. **M-Pesa payment/reconciliation** — Local automated evidence; workflow not exhaustively verified. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 3 associated modules. Full file links are in the inventory JSON.
33. **Sales orders and quotations** — Local automated evidence; workflow not exhaustively verified. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 1 associated modules. Full file links are in the inventory JSON.
34. **Purchase orders/suppliers** — Local automated evidence; workflow not exhaustively verified. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 1 associated modules. Full file links are in the inventory JSON.
35. **Returns and proration** — Local automated evidence; workflow not exhaustively verified. Frontend: 1 passing / 0 failing assertions across 1 files; Python: 1 associated modules. Full file links are in the inventory JSON.
36. **Item exchanges** — Local automated evidence; workflow not exhaustively verified. Frontend: 24 passing / 0 failing assertions across 6 files; Python: 3 associated modules. Full file links are in the inventory JSON.
37. **Drafts and invoice management** — Local automated evidence; workflow not exhaustively verified. Frontend: 25 passing / 0 failing assertions across 8 files; Python: 0 associated modules. Full file links are in the inventory JSON.
38. **Invoice cancellation** — Local automated evidence; workflow not exhaustively verified. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 1 associated modules. Full file links are in the inventory JSON.
39. **Recovery/retry and reconciliation** — Local automated evidence; workflow not exhaustively verified. Frontend: 35 passing / 0 failing assertions across 5 files; Python: 0 associated modules. Full file links are in the inventory JSON.
40. **Invoice sharing** — Local automated evidence; workflow not exhaustively verified. Frontend: 7 passing / 0 failing assertions across 2 files; Python: 0 associated modules. Full file links are in the inventory JSON.
41. **Invoice timestamps** — Local automated evidence; workflow not exhaustively verified. Frontend: 3 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
42. **Browser and QZ printing** — Local automated evidence; workflow not exhaustively verified. Frontend: 58 passing / 0 failing assertions across 11 files; Python: 1 associated modules. Full file links are in the inventory JSON.
43. **Barcode labels/designer** — Local automated evidence; workflow not exhaustively verified. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 1 associated modules. Full file links are in the inventory JSON.
44. **Offline IndexedDB/cache** — Local automated evidence; workflow not exhaustively verified. Frontend: 146 passing / 0 failing assertions across 28 files; Python: 11 associated modules. Full file links are in the inventory JSON.
45. **Offline master-data bootstrap** — Local automated evidence; workflow not exhaustively verified. Frontend: 40 passing / 0 failing assertions across 5 files; Python: 10 associated modules. Full file links are in the inventory JSON.
46. **Outbox and idempotent sync** — Local automated evidence; workflow not exhaustively verified. Frontend: 15 passing / 0 failing assertions across 3 files; Python: 0 associated modules. Full file links are in the inventory JSON.
47. **Scoped cart restart recovery** — Local automated evidence; workflow not exhaustively verified. Frontend: 17 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
48. **Customer display** — Local automated evidence; workflow not exhaustively verified. Frontend: 4 passing / 0 failing assertions across 1 files; Python: 0 associated modules. Full file links are in the inventory JSON.
49. **Reports and dashboards** — Local automated evidence; workflow not exhaustively verified. Frontend: 43 passing / 0 failing assertions across 8 files; Python: 2 associated modules. Full file links are in the inventory JSON.
50. **Cash movements** — Local automated evidence; workflow not exhaustively verified. Frontend: 4 passing / 0 failing assertions across 1 files; Python: 2 associated modules. Full file links are in the inventory JSON.
51. **Workspace cards/buttons/columns** — Local automated evidence; workflow not exhaustively verified. Frontend: 39 passing / 0 failing assertions across 7 files; Python: 2 associated modules. Full file links are in the inventory JSON.
52. **Themes, RTL and responsive layout** — Local automated evidence; workflow not exhaustively verified. Frontend: 21 passing / 0 failing assertions across 6 files; Python: 0 associated modules. Full file links are in the inventory JSON.
53. **Loading and notifications** — Local automated evidence; workflow not exhaustively verified. Frontend: 25 passing / 0 failing assertions across 5 files; Python: 0 associated modules. Full file links are in the inventory JSON.
54. **Safe Refresh and update recovery** — Local automated evidence; workflow not exhaustively verified. Frontend: 26 passing / 0 failing assertions across 4 files; Python: 0 associated modules. Full file links are in the inventory JSON.
55. **Electron desktop packaging** — Static/configuration evidence only. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 0 associated modules. Full file links are in the inventory JSON.
56. **Server/network diagnostics** — Static/configuration evidence only. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 0 associated modules. Full file links are in the inventory JSON.
57. **Supervisor and profile authorization** — Local automated evidence; workflow not exhaustively verified. Frontend: 17 passing / 0 failing assertions across 2 files; Python: 3 associated modules. Full file links are in the inventory JSON.
58. **ERPNext 15/16 migrations/compatibility** — Local automated evidence; workflow not exhaustively verified. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 4 associated modules. Full file links are in the inventory JSON.
59. **Frappe pages/forms and API contracts** — Local automated evidence; workflow not exhaustively verified. Frontend: 0 passing / 0 failing assertions across 0 files; Python: 2 associated modules. Full file links are in the inventory JSON.
60. **Test/environment completeness** — Local automated evidence; workflow not exhaustively verified. Frontend: 1361 passing / 4 failing assertions across 255 files; Python: 69 associated modules. Full file links are in the inventory JSON.

## Page-by-page inventory

- `/` — redirect; `router redirect`. redirect: /pos.
- `/pos` — POS; `frontend/src/posapp/components/pos/shell/Pos.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/orders` — Orders; `frontend/src/posapp/components/pos/purchase/PurchaseOrders.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/payments` — Payments; `frontend/src/posapp/components/pos/shell/PayView.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/gift-cards` — Gift Cards; `frontend/src/posapp/components/pos/wallet/GiftCardsView.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/dashboard` — Awesome Dashboard; `frontend/src/posapp/components/reports/Reports.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/reports` — Reports; `frontend/src/posapp/components/reports/Reports.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/barcode` — Barcode Printing; `frontend/src/posapp/components/pos/shell/BarcodePrinting.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/cash-movement` — Cash Movement; `frontend/src/posapp/components/pos/cash/CashMovementView.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/closing` — Close Shift; `frontend/src/posapp/components/pos/shell/ClosingDialog.vue`. 390px light/LTR: mounted-empty-or-hidden; 1366px dark/RTL: mounted-empty-or-hidden.
- `/customer-display` — Customer Display; `frontend/src/posapp/components/customer_display/CustomerDisplay.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/offline-route-unavailable` — Route Unavailable; `frontend/src/posapp/components/system/OfflineRouteUnavailable.vue`. 390px light/LTR: mounted-mocked; 1366px dark/RTL: mounted-mocked.
- `/:pathMatch(.*)*` — redirect; `router redirect`. redirect: /pos.

## Component-by-component checklist

All rows below have separate SFC script/template compilation and frontend lint evidence. Mounted means a mock-context smoke check, not a complete user flow. Empty/hidden entries need dedicated state fixtures.

1. [App.vue](../../frontend/src/posapp/App.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
2. [Navbar.vue](../../frontend/src/posapp/components/Navbar.vue) — mounted-mocked; direct test files: 1; import-linked test files: 1.
3. [OfflineInvoices.vue](../../frontend/src/posapp/components/OfflineInvoices.vue) — needs-context-or-investigation; direct test files: 1; import-linked test files: 2 | Cannot access 'loadVersion' before initialization.
4. [CustomerDisplay.vue](../../frontend/src/posapp/components/customer_display/CustomerDisplay.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
5. [AboutDialog.vue](../../frontend/src/posapp/components/navbar/AboutDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
6. [CacheUsageMeter.vue](../../frontend/src/posapp/components/navbar/CacheUsageMeter.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
7. [DatabaseUsageGadget.vue](../../frontend/src/posapp/components/navbar/DatabaseUsageGadget.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
8. [NavbarAppBar.vue](../../frontend/src/posapp/components/navbar/NavbarAppBar.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
9. [NavbarCashierPinForm.vue](../../frontend/src/posapp/components/navbar/NavbarCashierPinForm.vue) — mounted-mocked; direct test files: 2; import-linked test files: 4.
10. [NavbarDrawer.vue](../../frontend/src/posapp/components/navbar/NavbarDrawer.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
11. [NavbarInfoGadgets.vue](../../frontend/src/posapp/components/navbar/NavbarInfoGadgets.vue) — mounted-mocked; direct test files: 0; import-linked test files: 2.
12. [NavbarMenu.vue](../../frontend/src/posapp/components/navbar/NavbarMenu.vue) — mounted-mocked; direct test files: 2; import-linked test files: 3.
13. [NavbarSettingsPanel.vue](../../frontend/src/posapp/components/navbar/NavbarSettingsPanel.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
14. [NotificationBell.vue](../../frontend/src/posapp/components/navbar/NotificationBell.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
15. [OfflineStatusPanel.vue](../../frontend/src/posapp/components/navbar/OfflineStatusPanel.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
16. [QzTrayDialog.vue](../../frontend/src/posapp/components/navbar/QzTrayDialog.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 4.
17. [ServerUsageGadget.vue](../../frontend/src/posapp/components/navbar/ServerUsageGadget.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
18. [StatusIndicator.vue](../../frontend/src/posapp/components/navbar/StatusIndicator.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
19. [Invoice.vue](../../frontend/src/posapp/components/pos/Invoice.vue) — mounted-mocked; direct test files: 1; import-linked test files: 1.
20. [Payments.vue](../../frontend/src/posapp/components/pos/Payments.vue) — mounted-mocked; direct test files: 1; import-linked test files: 1.
21. [CashMovementForm.vue](../../frontend/src/posapp/components/pos/cash/CashMovementForm.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
22. [CashMovementHistory.vue](../../frontend/src/posapp/components/pos/cash/CashMovementHistory.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
23. [CashMovementView.vue](../../frontend/src/posapp/components/pos/cash/CashMovementView.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
24. [ClosingHeader.vue](../../frontend/src/posapp/components/pos/closing/ClosingHeader.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
25. [PaymentReconciliation.vue](../../frontend/src/posapp/components/pos/closing/PaymentReconciliation.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
26. [ShiftOverview.vue](../../frontend/src/posapp/components/pos/closing/ShiftOverview.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
27. [Customer.vue](../../frontend/src/posapp/components/pos/customer/Customer.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
28. [NewAddress.vue](../../frontend/src/posapp/components/pos/customer/NewAddress.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
29. [UpdateCustomer.vue](../../frontend/src/posapp/components/pos/dialogs/customer/UpdateCustomer.vue) — mounted-mocked; direct test files: 0; import-linked test files: 2.
30. [SupplierDialog.vue](../../frontend/src/posapp/components/pos/dialogs/purchase/SupplierDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
31. [CashierHandoverSummary.vue](../../frontend/src/posapp/components/pos/employee/CashierHandoverSummary.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 2.
32. [EmployeeSwitchDialog.vue](../../frontend/src/posapp/components/pos/employee/EmployeeSwitchDialog.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 2.
33. [ExchangeStatusPanel.vue](../../frontend/src/posapp/components/pos/exchange/ExchangeStatusPanel.vue) — mounted-mocked; direct test files: 1; import-linked test files: 3.
34. [Drafts.vue](../../frontend/src/posapp/components/pos/flows/Drafts.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
35. [InvoiceManagement.vue](../../frontend/src/posapp/components/pos/flows/InvoiceManagement.vue) — mounted-mocked; direct test files: 5; import-linked test files: 5.
36. [InvoiceMiniReceipt.vue](../../frontend/src/posapp/components/pos/flows/InvoiceMiniReceipt.vue) — mounted-mocked; direct test files: 1; import-linked test files: 6.
37. [Returns.vue](../../frontend/src/posapp/components/pos/flows/Returns.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
38. [SalesOrders.vue](../../frontend/src/posapp/components/pos/flows/SalesOrders.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
39. [BatchSerialSelectionDialog.vue](../../frontend/src/posapp/components/pos/invoice/BatchSerialSelectionDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
40. [CancelSaleDialog.vue](../../frontend/src/posapp/components/pos/invoice/CancelSaleDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
41. [CartItemRow.vue](../../frontend/src/posapp/components/pos/invoice/CartItemRow.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
42. [CounterGridEntryRow.vue](../../frontend/src/posapp/components/pos/invoice/CounterGridEntryRow.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
43. [DeliveryCharges.vue](../../frontend/src/posapp/components/pos/invoice/DeliveryCharges.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
44. [InvoiceActionButtons.vue](../../frontend/src/posapp/components/pos/invoice/InvoiceActionButtons.vue) — mounted-mocked; direct test files: 1; import-linked test files: 3.
45. [InvoiceCardLayout.vue](../../frontend/src/posapp/components/pos/invoice/InvoiceCardLayout.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
46. [InvoiceCustomerSection.vue](../../frontend/src/posapp/components/pos/invoice/InvoiceCustomerSection.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
47. [InvoiceItemsActionToolbar.vue](../../frontend/src/posapp/components/pos/invoice/InvoiceItemsActionToolbar.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
48. [InvoiceSummary.vue](../../frontend/src/posapp/components/pos/invoice/InvoiceSummary.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
49. [ItemSalesHistoryModal.vue](../../frontend/src/posapp/components/pos/invoice/ItemSalesHistoryModal.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
50. [ItemsTable.vue](../../frontend/src/posapp/components/pos/invoice/ItemsTable.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
51. [ItemsTableExpandedRow.vue](../../frontend/src/posapp/components/pos/invoice/ItemsTableExpandedRow.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
52. [MultiCurrencyRow.vue](../../frontend/src/posapp/components/pos/invoice/MultiCurrencyRow.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
53. [PackedItemsDialog.vue](../../frontend/src/posapp/components/pos/invoice/PackedItemsDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
54. [ParkedOrdersList.vue](../../frontend/src/posapp/components/pos/invoice/ParkedOrdersList.vue) — mounted-mocked; direct test files: 1; import-linked test files: 3.
55. [ParkedOrdersRail.vue](../../frontend/src/posapp/components/pos/invoice/ParkedOrdersRail.vue) — mounted-empty-or-hidden; direct test files: 2; import-linked test files: 2.
56. [PostingDateRow.vue](../../frontend/src/posapp/components/pos/invoice/PostingDateRow.vue) — mounted-mocked; direct test files: 1; import-linked test files: 1.
57. [PriceListRateDialog.vue](../../frontend/src/posapp/components/pos/invoice/PriceListRateDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
58. [RetailCartList.vue](../../frontend/src/posapp/components/pos/invoice/RetailCartList.vue) — mounted-mocked; direct test files: 1; import-linked test files: 1.
59. [SavedCartRecovery.vue](../../frontend/src/posapp/components/pos/invoice/SavedCartRecovery.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 2.
60. [CameraScanner.vue](../../frontend/src/posapp/components/pos/items/CameraScanner.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
61. [ItemActionToolbar.vue](../../frontend/src/posapp/components/pos/items/ItemActionToolbar.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
62. [ItemCard.vue](../../frontend/src/posapp/components/pos/items/ItemCard.vue) — mounted-mocked; direct test files: 2; import-linked test files: 3.
63. [ItemHeader.vue](../../frontend/src/posapp/components/pos/items/ItemHeader.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
64. [ItemQuickEditDialog.vue](../../frontend/src/posapp/components/pos/items/ItemQuickEditDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
65. [ItemRateInfoMenu.vue](../../frontend/src/posapp/components/pos/items/ItemRateInfoMenu.vue) — mounted-mocked; direct test files: 0; import-linked test files: 3.
66. [ItemSettingsDialog.vue](../../frontend/src/posapp/components/pos/items/ItemSettingsDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
67. [ItemsSelector.vue](../../frontend/src/posapp/components/pos/items/ItemsSelector.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 1.
68. [ItemsSelectorCards.vue](../../frontend/src/posapp/components/pos/items/ItemsSelectorCards.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
69. [ItemsSelectorTable.vue](../../frontend/src/posapp/components/pos/items/ItemsSelectorTable.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
70. [NewItemDialog.vue](../../frontend/src/posapp/components/pos/items/NewItemDialog.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 2.
71. [PharmacyItemSearchTable.vue](../../frontend/src/posapp/components/pos/items/PharmacyItemSearchTable.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
72. [RetailItemFilters.vue](../../frontend/src/posapp/components/pos/items/RetailItemFilters.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
73. [ScanErrorDialog.vue](../../frontend/src/posapp/components/pos/items/ScanErrorDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
74. [Variants.vue](../../frontend/src/posapp/components/pos/items/Variants.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
75. [PosCoupons.vue](../../frontend/src/posapp/components/pos/offers/PosCoupons.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
76. [PosOffers.vue](../../frontend/src/posapp/components/pos/offers/PosOffers.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
77. [BelowCostOverrideDialog.vue](../../frontend/src/posapp/components/pos/payments/BelowCostOverrideDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
78. [ChangeCurrencyHelper.vue](../../frontend/src/posapp/components/pos/payments/ChangeCurrencyHelper.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
79. [InvoiceTotals.vue](../../frontend/src/posapp/components/pos/payments/InvoiceTotals.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
80. [Mpesa-Payments.vue](../../frontend/src/posapp/components/pos/payments/Mpesa-Payments.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
81. [PaymentActionButtons.vue](../../frontend/src/posapp/components/pos/payments/PaymentActionButtons.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
82. [PaymentAdditionalInfo.vue](../../frontend/src/posapp/components/pos/payments/PaymentAdditionalInfo.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
83. [PaymentConfirmationDialog.vue](../../frontend/src/posapp/components/pos/payments/PaymentConfirmationDialog.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 2.
84. [PaymentCustomerCreditDetails.vue](../../frontend/src/posapp/components/pos/payments/PaymentCustomerCreditDetails.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
85. [PaymentDialogs.vue](../../frontend/src/posapp/components/pos/payments/PaymentDialogs.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
86. [PaymentGiftCardSection.vue](../../frontend/src/posapp/components/pos/payments/PaymentGiftCardSection.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 2.
87. [PaymentMethods.vue](../../frontend/src/posapp/components/pos/payments/PaymentMethods.vue) — mounted-empty-or-hidden; direct test files: 2; import-linked test files: 3.
88. [PaymentOptions.vue](../../frontend/src/posapp/components/pos/payments/PaymentOptions.vue) — mounted-mocked; direct test files: 2; import-linked test files: 3.
89. [PaymentPurchaseOrder.vue](../../frontend/src/posapp/components/pos/payments/PaymentPurchaseOrder.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 1.
90. [PaymentRedemption.vue](../../frontend/src/posapp/components/pos/payments/PaymentRedemption.vue) — mounted-mocked; direct test files: 1; import-linked test files: 1.
91. [PaymentSelectionFields.vue](../../frontend/src/posapp/components/pos/payments/PaymentSelectionFields.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
92. [PaymentSummary.vue](../../frontend/src/posapp/components/pos/payments/PaymentSummary.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
93. [PurchaseDraftDialog.vue](../../frontend/src/posapp/components/pos/purchase/PurchaseDraftDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
94. [PurchaseHeader.vue](../../frontend/src/posapp/components/pos/purchase/PurchaseHeader.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
95. [PurchaseItemsTable.vue](../../frontend/src/posapp/components/pos/purchase/PurchaseItemsTable.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
96. [PurchaseManagementDialog.vue](../../frontend/src/posapp/components/pos/purchase/PurchaseManagementDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
97. [PurchaseOrders.vue](../../frontend/src/posapp/components/pos/purchase/PurchaseOrders.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
98. [PurchasePaymentDialog.vue](../../frontend/src/posapp/components/pos/purchase/PurchasePaymentDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
99. [DateRangeFilter.vue](../../frontend/src/posapp/components/pos/shared/DateRangeFilter.vue) — mounted-mocked; direct test files: 1; import-linked test files: 6.
100. [DocumentSourceSelector.vue](../../frontend/src/posapp/components/pos/shared/DocumentSourceSelector.vue) — mounted-mocked; direct test files: 0; import-linked test files: 7.
101. [BarcodePrinting.vue](../../frontend/src/posapp/components/pos/shell/BarcodePrinting.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
102. [ClosingDialog.vue](../../frontend/src/posapp/components/pos/shell/ClosingDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
103. [CounterGridHealthStrip.vue](../../frontend/src/posapp/components/pos/shell/CounterGridHealthStrip.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
104. [ImportSourceDialog.vue](../../frontend/src/posapp/components/pos/shell/ImportSourceDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
105. [LabelDesigner.vue](../../frontend/src/posapp/components/pos/shell/LabelDesigner.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
106. [LabelDesignerPanel.vue](../../frontend/src/posapp/components/pos/shell/LabelDesignerPanel.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
107. [PayView.vue](../../frontend/src/posapp/components/pos/shell/PayView.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
108. [Pos.vue](../../frontend/src/posapp/components/pos/shell/Pos.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
109. [TemplateLibrary.vue](../../frontend/src/posapp/components/pos/shell/TemplateLibrary.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
110. [VerificationDialog.vue](../../frontend/src/posapp/components/pos/shell/VerificationDialog.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
111. [OpeningDialog.vue](../../frontend/src/posapp/components/pos/shift/OpeningDialog.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
112. [GiftCardDialog.vue](../../frontend/src/posapp/components/pos/wallet/GiftCardDialog.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 2.
113. [GiftCardsView.vue](../../frontend/src/posapp/components/pos/wallet/GiftCardsView.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
114. [PayActionButtons.vue](../../frontend/src/posapp/components/pos_pay/PayActionButtons.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
115. [PayInvoicesTable.vue](../../frontend/src/posapp/components/pos_pay/PayInvoicesTable.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
116. [PayMpesaSection.vue](../../frontend/src/posapp/components/pos_pay/PayMpesaSection.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
117. [PayPartySelector.vue](../../frontend/src/posapp/components/pos_pay/PayPartySelector.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
118. [PayTotalsSidebar.vue](../../frontend/src/posapp/components/pos_pay/PayTotalsSidebar.vue) — mounted-mocked; direct test files: 1; import-linked test files: 1.
119. [PayUnallocatedTable.vue](../../frontend/src/posapp/components/pos_pay/PayUnallocatedTable.vue) — mounted-empty-or-hidden; direct test files: 0; import-linked test files: 0.
120. [Reports.vue](../../frontend/src/posapp/components/reports/Reports.vue) — mounted-mocked; direct test files: 1; import-linked test files: 1.
121. [BranchLocationSection.vue](../../frontend/src/posapp/components/reports/components/BranchLocationSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
122. [CustomerReportSection.vue](../../frontend/src/posapp/components/reports/components/CustomerReportSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
123. [DashboardHeader.vue](../../frontend/src/posapp/components/reports/components/DashboardHeader.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
124. [DashboardTabs.vue](../../frontend/src/posapp/components/reports/components/DashboardTabs.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
125. [DiscountVoidReturnSection.vue](../../frontend/src/posapp/components/reports/components/DiscountVoidReturnSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
126. [EmptyState.vue](../../frontend/src/posapp/components/reports/components/EmptyState.vue) — mounted-mocked; direct test files: 1; import-linked test files: 3.
127. [FinanceSection.vue](../../frontend/src/posapp/components/reports/components/FinanceSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
128. [InsightRow.vue](../../frontend/src/posapp/components/reports/components/InsightRow.vue) — mounted-mocked; direct test files: 1; import-linked test files: 3.
129. [InventoryInsightsSection.vue](../../frontend/src/posapp/components/reports/components/InventoryInsightsSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
130. [InventoryStatusSection.vue](../../frontend/src/posapp/components/reports/components/InventoryStatusSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
131. [MetricCard.vue](../../frontend/src/posapp/components/reports/components/MetricCard.vue) — mounted-mocked; direct test files: 1; import-linked test files: 3.
132. [PaymentBreakdownSection.vue](../../frontend/src/posapp/components/reports/components/PaymentBreakdownSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
133. [ProductInsightsSection.vue](../../frontend/src/posapp/components/reports/components/ProductInsightsSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
134. [ReorderSuggestionsSection.vue](../../frontend/src/posapp/components/reports/components/ReorderSuggestionsSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
135. [SalesOverviewCards.vue](../../frontend/src/posapp/components/reports/components/SalesOverviewCards.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
136. [SalesSummarySection.vue](../../frontend/src/posapp/components/reports/components/SalesSummarySection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
137. [SalesTrendSection.vue](../../frontend/src/posapp/components/reports/components/SalesTrendSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
138. [StaffPerformanceSection.vue](../../frontend/src/posapp/components/reports/components/StaffPerformanceSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
139. [StockMovementSection.vue](../../frontend/src/posapp/components/reports/components/StockMovementSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
140. [SummaryMetric.vue](../../frontend/src/posapp/components/reports/components/SummaryMetric.vue) — mounted-mocked; direct test files: 1; import-linked test files: 3.
141. [SupplierPurchaseSection.vue](../../frontend/src/posapp/components/reports/components/SupplierPurchaseSection.vue) — mounted-mocked; direct test files: 1; import-linked test files: 2.
142. [TrendPanel.vue](../../frontend/src/posapp/components/reports/components/TrendPanel.vue) — mounted-mocked; direct test files: 1; import-linked test files: 3.
143. [OfflineRouteUnavailable.vue](../../frontend/src/posapp/components/system/OfflineRouteUnavailable.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
144. [ColumnOrderHeader.vue](../../frontend/src/posapp/components/ui/ColumnOrderHeader.vue) — mounted-mocked; direct test files: 0; import-linked test files: 3.
145. [ColumnResizeHandle.vue](../../frontend/src/posapp/components/ui/ColumnResizeHandle.vue) — mounted-mocked; direct test files: 0; import-linked test files: 3.
146. [CustomizableButtonLayout.vue](../../frontend/src/posapp/components/ui/CustomizableButtonLayout.vue) — mounted-mocked; direct test files: 1; import-linked test files: 4.
147. [LoadingOverlay.vue](../../frontend/src/posapp/components/ui/LoadingOverlay.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
148. [RowReorderHandle.vue](../../frontend/src/posapp/components/ui/RowReorderHandle.vue) — mounted-mocked; direct test files: 0; import-linked test files: 6.
149. [SafeRefreshDialog.vue](../../frontend/src/posapp/components/ui/SafeRefreshDialog.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 1.
150. [Skeleton.vue](../../frontend/src/posapp/components/ui/Skeleton.vue) — mounted-mocked; direct test files: 0; import-linked test files: 1.
151. [UpdatePrompt.vue](../../frontend/src/posapp/components/ui/UpdatePrompt.vue) — mounted-empty-or-hidden; direct test files: 1; import-linked test files: 1.
152. [WorkspaceCustomizer.vue](../../frontend/src/posapp/components/ui/WorkspaceCustomizer.vue) — mounted-empty-or-hidden; direct test files: 2; import-linked test files: 2.
153. [CustomerDisplayLayout.vue](../../frontend/src/posapp/layouts/CustomerDisplayLayout.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.
154. [DefaultLayout.vue](../../frontend/src/posapp/layouts/DefaultLayout.vue) — mounted-mocked; direct test files: 0; import-linked test files: 0.

## Frappe forms, pages and reports

Definitions parse, but runtime checks require the excluded Frappe bench.

- **Frappe DocType: Sales Invoice Reference** — `posawesome/compat/sales_invoice_reference.json`; schema/static evidence only.
- **Frappe DocType: Barcode Label Template** — `posawesome/posawesome/doctype/barcode_label_template/barcode_label_template.json`; schema/static evidence only.
- **Frappe DocType: Barcode Print Log** — `posawesome/posawesome/doctype/barcode_print_log/barcode_print_log.json`; schema/static evidence only.
- **Frappe DocType: Delivery Charges** — `posawesome/posawesome/doctype/delivery_charges/delivery_charges.json`; schema/static evidence only.
- **Frappe DocType: Delivery Charges POS Profile** — `posawesome/posawesome/doctype/delivery_charges_pos_profile/delivery_charges_pos_profile.json`; schema/static evidence only.
- **Frappe DocType: Mpesa C2B Register URL** — `posawesome/posawesome/doctype/mpesa_c2b_register_url/mpesa_c2b_register_url.json`; schema/static evidence only.
- **Frappe DocType: Mpesa Payment Register** — `posawesome/posawesome/doctype/mpesa_payment_register/mpesa_payment_register.json`; schema/static evidence only.
- **Frappe DocType: POS Allowed Currency** — `posawesome/posawesome/doctype/pos_allowed_currency/pos_allowed_currency.json`; schema/static evidence only.
- **Frappe DocType: POS Allowed Expense Account** — `posawesome/posawesome/doctype/pos_allowed_expense_account/pos_allowed_expense_account.json`; schema/static evidence only.
- **Frappe DocType: POS Allowed Selling Price List** — `posawesome/posawesome/doctype/pos_allowed_selling_price_list/pos_allowed_selling_price_list.json`; schema/static evidence only.
- **Frappe DocType: POS Allowed Source Account** — `posawesome/posawesome/doctype/pos_allowed_source_account/pos_allowed_source_account.json`; schema/static evidence only.
- **Frappe DocType: POS Awesome Print Format Rule** — `posawesome/posawesome/doctype/pos_awesome_print_format_rule/pos_awesome_print_format_rule.json`; schema/static evidence only.
- **Frappe DocType: POS Cash Movement** — `posawesome/posawesome/doctype/pos_cash_movement/pos_cash_movement.json`; schema/static evidence only.
- **Frappe DocType: POS Closing Shift** — `posawesome/posawesome/doctype/pos_closing_shift/pos_closing_shift.json`; schema/static evidence only.
- **Frappe DocType: POS Closing Shift Detail** — `posawesome/posawesome/doctype/pos_closing_shift_detail/pos_closing_shift_detail.json`; schema/static evidence only.
- **Frappe DocType: POS Closing Shift Taxes** — `posawesome/posawesome/doctype/pos_closing_shift_taxes/pos_closing_shift_taxes.json`; schema/static evidence only.
- **Frappe DocType: POS Coupon** — `posawesome/posawesome/doctype/pos_coupon/pos_coupon.json`; schema/static evidence only.
- **Frappe DocType: POS Coupon Detail** — `posawesome/posawesome/doctype/pos_coupon_detail/pos_coupon_detail.json`; schema/static evidence only.
- **Frappe DocType: POS Currency Change Return** — `posawesome/posawesome/doctype/pos_currency_change_return/pos_currency_change_return.json`; schema/static evidence only.
- **Frappe DocType: POS Gift Card** — `posawesome/posawesome/doctype/pos_gift_card/pos_gift_card.json`; schema/static evidence only.
- **Frappe DocType: POS Gift Card Redemption** — `posawesome/posawesome/doctype/pos_gift_card_redemption/pos_gift_card_redemption.json`; schema/static evidence only.
- **Frappe DocType: POS Gift Card Transaction** — `posawesome/posawesome/doctype/pos_gift_card_transaction/pos_gift_card_transaction.json`; schema/static evidence only.
- **Frappe DocType: POS Invoice Submission Ledger** — `posawesome/posawesome/doctype/pos_invoice_submission_ledger/pos_invoice_submission_ledger.json`; schema/static evidence only.
- **Frappe DocType: POS Item Exchange** — `posawesome/posawesome/doctype/pos_item_exchange/pos_item_exchange.json`; schema/static evidence only.
- **Frappe DocType: POS Offer** — `posawesome/posawesome/doctype/pos_offer/pos_offer.json`; schema/static evidence only.
- **Frappe DocType: POS Offer Detail** — `posawesome/posawesome/doctype/pos_offer_detail/pos_offer_detail.json`; schema/static evidence only.
- **Frappe DocType: POS Opening Shift** — `posawesome/posawesome/doctype/pos_opening_shift/pos_opening_shift.json`; schema/static evidence only.
- **Frappe DocType: POS Opening Shift Detail** — `posawesome/posawesome/doctype/pos_opening_shift_detail/pos_opening_shift_detail.json`; schema/static evidence only.
- **Frappe DocType: POS Payment Entry Reference** — `posawesome/posawesome/doctype/pos_payment_entry_reference/pos_payment_entry_reference.json`; schema/static evidence only.
- **Frappe DocType: POSA Sales Person Filter** — `posawesome/posawesome/doctype/posa_sales_person_filter/posa_sales_person_filter.json`; schema/static evidence only.
- **Frappe DocType: Referral Code** — `posawesome/posawesome/doctype/referral_code/referral_code.json`; schema/static evidence only.
- **Frappe DocType: Scale Barcode Settings** — `posawesome/posawesome/doctype/scale_barcode_settings/scale_barcode_settings.json`; schema/static evidence only.
- **Frappe page: pos** — `posawesome/posawesome/page/pos/pos.json`; schema/static evidence only.
- **Frappe page: posapp** — `posawesome/posawesome/page/posapp/posapp.json`; schema/static evidence only.
- **Frappe report: POS Item Exchange Audit** — `posawesome/posawesome/report/pos_item_exchange_audit/pos_item_exchange_audit.json`; schema/static evidence only.

## Full machine-readable inventory

See [local-full-2026-11-30-inventory.json](local-full-2026-11-30-inventory.json) for all 831 records, every route/API/settings entry, per-component status, direct test links, overlapping import-linked counts, and limitations. The searchable Canvas embeds a compact version of these same records.

## Commands and scope

- Full frontend Vitest JSON reporter with `--maxWorkers=2 --minWorkers=1`; focused failure rerun; diagnostic copies using jsdom/profile scope and explicit New Item listener.
- `eslint . --format json`; `npm run build`; separate compiler-sfc script/template checks for every Vue file.
- Python AST parsing; each of 69 unittest modules run in a separate process to isolate Frappe test stubs.
- Synthetic local Edge mounts: 154 components plus 22 route variants; external requests/printing suppressed.
- `node --test scripts/verify_build_artifacts.test.mjs scripts/pos_profile_form.test.mjs`; `node scripts/electron_smoke_check.mjs`.
- Local `offline-pos-navigation.spec.ts`; `node scripts/verify-retail-layout.mjs` with Edge.

## Files changed and cleanup

- Only this final report and its final inventory JSON are retained/committed in the repository. No application code or committed tests changed.
- Generated logs, raw JSON, screenshots, audit runners and temporary diagnostic test copies are archived outside Git. The two abandoned `.audit-local-ui-*` frontend harness files are archived as well.
- No dependencies installed, live site accessed, invoices submitted, printer jobs sent, push, merge or deployment performed.

## Remaining verification

- Compilation/lint is not functional verification.
- Import-linked tests are not statement/branch coverage.
- Synthetic mount success is not end-to-end correctness; mock API shapes and roles were supplied.
- Closing route was hidden/empty in both mocked variants.
- 32 Frappe forms, 2 Desk pages, 1 report and native ERPNext profile fields need a bench for runtime verification.
- 138 settings are fixture-defined custom fields, not every native ERPNext setting or dynamically patched server field.
- No real invoice submission, payment provider, physical printer/scanner/camera, Electron installation or live offline replay was exercised.

Suggested report commit: `docs: record complete local POS inventory and audit findings`.
