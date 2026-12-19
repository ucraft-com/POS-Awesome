# Feature Contracts

This file defines how major POS features are connected.

Codex must check this file before changing any related feature.

## Workspace Layout Contract

- Layout preferences change presentation only; profile-controlled visibility and sale actions retain their existing authorization and business behavior.
- Card widths retain the legacy 3–12 span representation but accept fractional spans. Button widths accept percentage numbers alongside legacy Auto/Single/Double presets. Never round saved continuous widths to layout columns.
- Table columns use pixel widths through the shared column-width composable. Cards and buttons share gap-aware percentage/pixel conversion so one pointer pixel produces one rendered pixel.
- Preview edits stay in memory until Apply. Cancel, scope changes, interrupted pointers and unmounts must stop active interactions and preserve the appropriate saved/preview snapshot.
- Preferences remain browser-local and scoped to the existing cashier/profile/view keys. No layout preference enters invoice, offline outbox, printing or report payloads.
- Motion must respect reduced-motion preferences and must never delay live pointer resizing. Automatic narrow-screen layouts remain responsive; explicit card widths can still be edited on narrow POS panes.

---

## 1. Pricing Contract

Pricing is linked with:

- Item master
- Item price
- Customer price list
- POS Profile price list
- POS Profile currency
- POS Profile company
- Pricing Rule
- UOM conversion
- Manual rate change
- Discount percentage
- Discount amount
- Tax calculation
- Cart total
- Payment total
- Sales Invoice payload
- Print receipt
- Offline cache

Rules:

- Price must be resolved from one shared pricing flow.
- Manual rate should not be overwritten unless ERPNext behavior requires it.
- Customer price list should take priority over POS Profile price list when configured.
- Pricing changes must check POS Profile price list and customer-specific price list priority.
- UOM conversion must not inflate or deflate prices incorrectly.
- Multi-currency conversion must be handled consistently.
- Discount percentage and discount amount must not fight each other.
- Cart totals, payment totals, invoice payload, and printed totals must match.

---

## 2. Discount Contract

Discount is linked with:

- Item row
- Cart summary
- Invoice total
- Additional discount
- Payment screen
- Print receipt
- Backend invoice payload

Rules:

- Discount percentage and discount amount must remain synchronized.
- Changing one discount field must not reset item rate incorrectly.
- Zero rate should not be created unless explicitly allowed.
- Total discount must match printed and submitted invoice values.
- Discount logic should not be duplicated across screens.
- Under the POS Profile's `POS Supervisor Override` below-cost policy, draft
  invoice saves may defer pending approval so PAY can open the payment screen.
  Explicit approval on a draft still requires server authorization and a reason.
  Submission APIs (including background submission) and document submit hooks
  must require approval and record the server-resolved actor and floor details.
  Draft validation must not cache success that bypasses submission checks.
  Block, missing-cost, locked-item, and non-discountable policies still apply.

---

## 3. Cart Contract

Cart is linked with:

- Item search
- Barcode scan
- UOM selection
- POS Profile warehouse
- POS Profile customer
- POS Profile company
- Batch/serial logic
- Stock validation
- Pricing
- Discounts
- Taxes
- Payments
- Offline storage
- Sales Invoice creation
- Printing

Rules:

- Cart state is the source for visible cart data.
- Derived totals must be calculated consistently.
- Avoid separate total calculation logic in multiple screens.
- Cart should survive offline/online transitions safely.
- Large carts must remain performant.
- Cart defaults must respect POS Profile configuration.

---

## 4. Offline Cache Contract

Offline cache is linked with:

- Items
- Prices
- Customers
- Stock
- POS Profile
- POS Profile configuration
- Cart
- Sales Invoice sync
- Printing
- App version updates

Rules:

- Cached data shape must match API data shape as much as possible.
- Missing or stale cache must not crash the app.
- New build/version changes must not leave old IndexedDB data in a broken state.
- Sync transformations must be backward compatible where possible.
- Offline mode must use the same business rules as online mode wherever possible.
- Offline cache must refresh safely when POS Profile configuration changes.
- Offline pricing data must not depend on a record having been used online
  previously.
- Item Prices must preserve price list, UOM, currency, customer, and validity.
- Pricing Rule sync must include customer/group rules before a customer is
  selected offline.
- Multi-currency sync must cover price-list, invoice, company, and payment
  account currencies, including dated Currency Exchange records.
- Disabled, deleted, or out-of-scope pricing records must be removed locally.
- Offline cashier switching uses PIN-encrypted, server-signed grants scoped to
  the authenticated terminal user and authorized POS Profile. Cached names and
  client-supplied cashier fields are never replay authorization.
- Offline grants allow sales for the POS Profile's configured duration after
  preparation (1–168 hours, default 24). Duration changes apply to newly issued
  grants. Sync validates the
  sale capture instant against the grant and rechecks enabled status, profile
  membership, and PIN version. Valid sales may replay for up to 30 days.
- Offline switching does not grant supervisor permissions or create a new
  Frappe login/opening shift. The next online sale requires online PIN verification.
- Invoice posting date/time is captured before offline persistence and printing,
  using the site timezone when available. Explicit manual posting controls are
  preserved; retries must never replace sale time with reconnect time.
- Recovery acknowledges an invoice only with a named submitted document
  (`docstatus`/numeric `status` 1). Drafts, lost responses, exhausted retries and
  active sync leases remain pending/reviewable. Manual retry keeps the original
  request identity; reconciliation verifies the server before local completion.
- Pending counts include dead-letter and outbox-only records. Coordinator
  adoption preserves legacy requests and serializes cross-tab delivery claims.
- A local invoice may be deleted only before any send attempt; both queue copies
  and its local stock reservation must be handled together. Uncertain sends
  require reconciliation. Cache clearing must preserve unsynced writes and carts.
- Cart recovery is isolated by terminal user, cashier, company, POS Profile,
  warehouse, opening shift and browser tab. It reuses the invoice builder/loader,
  retains request identity and never restores a queued/completed sale as a new
  cart. Credentials and supervisor approvals are not restored from cart snapshots.
- After browser-session loss, adoption is explicit, requires an empty current
  cart and the identical terminal/cashier/POS/opening scope, and uses browser
  ownership locks to avoid taking a live tab's saved cart. The source remains
  intact until invoice loading and destination persistence succeed. Old snapshots
  without ownership evidence are retained for review, never guessed to be idle.
- POS Profile controls maximum offline cache age, Warn/Block behavior and
  explicit offline customer-credit redemption. Missing/stale records are never
  labelled fresh merely because a snapshot exists.
- Sync adapter completion must carry the same profile/company/warehouse scope
  into the coordinator's persisted state. Readiness displays and checkout share
  that evidence; legacy null scopes require an online refresh, not an automatic
  freshness upgrade. Recovery customer labels must never rewrite queued payloads.
- Local stock uses signed stock-UOM quantities. Refreshing server stock retains
  this device's unresolved reservations; availability on another disconnected
  terminal cannot be guaranteed and server stock checks remain authoritative.
- Cashier handover summaries/logs describe this device's offline sales for the
  current opening shift, grouped by currency. They do not create an accounting
  closing balance or change the opening-shift owner. An active exchange cannot
  move to another cashier.
- Invoice recovery supports Sales Invoice/POS Invoice only. Orders and quotations
  must retain their own online submission workflows.
- Safe Refresh flushes the scoped cashier cart and persistence queue, presents
  pending-work counts, and rechecks before navigation. Active payment/recovery,
  exchanges and sync operations block it. It never clears cache or submits work;
  expired delivery leases remain durable and do not permanently block reload.
  Device-wide saved cart and submission journal counts are shown separately from
  pending invoices: these journals can block cache deletion even with zero
  pending invoices. Cache-clear failures show their underlying error in the
  notification detail; they never bypass the recovery-data protection.

---

## 5. Printing Contract

Printing is linked with:

- Cart data
- Invoice data
- Customer
- Taxes
- Discounts
- UOM
- Payment methods
- QZ Tray
- Browser print
- ERPNext print format
- POS Profile print format
- POS Profile letter head

Rules:

- Printed totals must match submitted invoice totals.
- QZ Tray and browser print should use the same final invoice values.
- Receipt formatting changes must not change business calculations.
- Print output should not calculate totals differently from the invoice payload.
- Print settings should respect POS Profile configuration where applicable.
- Pending offline receipts can be reprinted from the durable recovery queue.
  Copies show their request identity and pending/draft status, retain original
  dates and amounts, and must not mutate the invoice, stock or delivery state.
  Server-draft copies require the profile's existing draft-print permission.
- Local raw printing must not fetch a replacement server document. Offline HTML
  and raw QZ receipts share paid/change normalization; uncertain QZ failures
  require explicit browser-fallback consent. Synced official receipts retain the
  server history/print workflow, not the local pending request ID as a docname.

---

## 6. Customer Contract

Customer selection is linked with:

- Customer price list
- Credit limit/outstanding balance if implemented
- Cart pricing refresh
- Taxes
- Discounts
- Sales Invoice payload
- Payment screen
- Print receipt
- Offline customer cache

Rules:

- Customer change must refresh all dependent pricing/tax fields safely.
- Customer-specific price list must be respected.
- Offline customer data must not crash pricing logic if optional fields are missing.

---

## 7. UOM Contract

UOM is linked with:

- Item master
- Barcode
- Price list
- Conversion factor
- Stock quantity
- Rate
- Discount
- Cart total
- Sales Invoice payload
- Print receipt

Rules:

- UOM conversion must be applied consistently.
- Rate must not be inflated because of wrong conversion direction.
- Quantity, stock, and invoice payload must use compatible UOM data.

---

## 8. POS Profile Contract

POS Profile is linked with:

- Company
- Warehouse
- Cost Center
- Customer
- Customer price list fallback
- POS Profile price list
- Currency
- Taxes and Charges
- Payment Methods
- Write Off Account
- Change Amount Account
- Stock validation
- Item filtering
- Customer filtering
- Offline cache
- Sync logic
- Sales Invoice payload
- Print format
- QZ Tray receipt
- POS opening and closing

Rules:

- POS Profile must be checked before changing any POS behavior.
- Do not hardcode company, warehouse, price list, payment method, tax, or print behavior.
- Customer-specific price list should take priority when configured, then POS Profile price list should be used as fallback.
- Stock, warehouse, and invoice payload must respect POS Profile configuration.
- Payment screen must respect payment methods configured in POS Profile.
- Print and receipt logic must respect POS Profile print settings where applicable.
- Offline cache must load and store POS Profile-dependent data safely.
- Custom POS Profile fields must be considered when present.

---

## 9. Item Exchange Contract

Item exchange is linked with:

- Original submitted Sales Invoice
- Return Sales Invoice
- Replacement Sales Invoice
- Customer and receivable account
- Pricing, discounts, taxes, UOM, and stock validation
- Payment difference and customer credit
- POS Profile return and exchange settings
- ERPNext payment reconciliation
- Printing, reports, and exchange audit records

Rules:

- Return and replacement documents must be submitted together in one online request.
- Both documents must use the same company, POS Profile, customer, and currency.
- The customer pays only the positive difference after applying the return credit.
- Excess return value remains customer credit unless an explicit refund flow is implemented.
- Exchange submission must be idempotent and must not use the offline invoice outbox.
- ERPNext/Frappe version 15 and 16 must use their supported credit-note reconciliation contract.
- POS Invoice mode must remain disabled until an equivalent reconciliation path is verified.
- Cancelling an exchange must reverse the reconciliation journal before cancelling the replacement and return invoices.
- Completed exchange audit records must not be deleted until every linked submitted document has been cancelled.
- An in-progress online exchange must survive a same-tab refresh without changing cashier, POS Profile, company, or opening shift scope.
- A lost submit response must recover the completed exchange by client request ID instead of creating another return or replacement invoice.
- Persisted exchange state must be cleared when the exchange finishes, is cancelled, expires, or belongs to a different cashier/POS scope.
