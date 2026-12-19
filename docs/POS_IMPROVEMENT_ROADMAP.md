# POS Awesome improvement roadmap

This roadmap tracks improvements to the ERPNext v16 retail and wholesale workflows. Each ID can be picked up independently once its dependencies are ready. Keep acceptance checks with the task so another contributor can reproduce the result.

Development PRs target `stage-develop`. Use a separate branch for each task and check for overlapping work before starting.

## How to pick up work

- **Open** means available to claim. Add your name and issue or PR link in the owner column and change the status to **In progress**.
- **In progress** means someone is working on it. Add a short handoff note if you stop.
- **In review** means the patch is ready for review. Link the PR and attach measured results or test output.
- **Done** means the acceptance checks passed and the change landed on `stage-develop`. Check the box and link the verifying PR or run.
- **Blocked** means a named dependency or decision prevents completion. Record that dependency and leave the box unchecked.
- Test against a disposable ERPNext v16 site. Use a separate POS Profile for each scenario when settings differ. Record the revision, runtime, terminal/browser, catalog and cart size, network conditions, sample count and result for performance work.

## Release 1 · Checkout, recovery and customer credit

| ID | Done | Status | Owner | Scope and acceptance checks |
| --- | --- | --- | --- | --- |
| POS-01 | [ ] | In review | @defendicon · [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Checkout benchmark.** Exercise cold start, cached keyboard/barcode lookup, scan-to-cart, quantity edits, tender selection and online submission. Record p50/p95 separately for local lookup, server lookup, input-to-visible-cart and submit-to-confirmation. Initial targets are cached scan/add p95 under 100 ms and ordinary online submit p95 at or below 2 s. Compare using the same catalog, profile, network and terminal. |
| POS-02 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Retail and wholesale presets.** Use the existing Counter Grid and Card View. Retail defaults should put scan, quantity, tender and print within keyboard reach. Wholesale should surface customer, UOM, rate, PO reference and due date. Exercise both layouts on desktop and tablet with the same profile business rules. |
| POS-03 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Receipt completion.** Verify scan → cash tender → authoritative invoice → receipt. Cover split tender, tax/discount totals, and both browser and QZ paths. For a printer timeout or ambiguous delivery, keep the invoice reference and provide a safe reprint action. Confirm a print retry does not submit another invoice. |
| POS-04 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Invoice Sync view.** Clarify queue state, show the original request ID and error, and distinguish loading/unreadable storage from an empty queue. Keep the existing scoped retry, reconcile, reprint and delete safeguards. Test an empty queue, a delayed/failed load, a draft and a conflicting sale, and profile switching. |
| POS-05 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Live offline replay.** Exercise the actual POS and ERPNext. Submit offline, refresh or restart the browser, reconnect, and verify exactly one submitted invoice for the original request ID with the original posting time and amounts. Repeat with response loss after server commit and a competing terminal. Verify unresolved stock/credit conflicts remain visible and that retry never double-posts stock or payments. Depends on POS-04 for cashier-facing verification. |
| POS-06 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Profile-scoped customer search.** Allow authorized online search while the current profile's local cache initializes. Avoid reading/writing another profile's cache and discard stale responses after switching profile. |
| POS-06B | [ ] | In review | [Active implementation](https://github.com/defendicon/POS-Awesome-V15/commit/00340a8bab6f691c1636ad7ba11889d0021c4dc0) | **Customer balance in Counter Grid.** Respect the balance visibility setting independently of posting-date permissions. Validate permissions and the distinction between unavailable and zero. Review an explicit refresh action after the balance presentation lands. |
| POS-07 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Credit sale and collection release check.** Submit a credit sale with due date on a credit-enabled profile, verify its ERPNext receivable and outstanding amount, receive a partial payment and verify Payment Entry allocation and reduced outstanding. Repeat for full payment, over-limit credit, permissions, and a company mismatch. Finish with a live cashier run on v16. Depends on POS-06. |

## Settings foundation · priority before the next feature

User priority: centralize POS Awesome configuration before extending store operations. Keep this work in draft PR [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168).

| ID | Done | Status | Owner | Scope and acceptance checks |
| --- | --- | --- | --- | --- |
| POS-SET-01 | [ ] | In review · design | [Settings map and interactive layout](settings-center/README.md) | Source-backed field inventory, unified Settings Center, explicit scopes, permissions, native ownership and migration plan. Design only; no production settings were moved. |
| POS-SET-02 | [ ] | In review | #3168 | Implement the registry/read adapter, authorized workspace route, reviewed saves, typed app settings and compatible migration in the order defined in the design. Verify native ownership, false/zero values, concurrent saves, offline invoices and cross-company permissions before removing old fields. Authorized center and reviewed saving for eight layout switches are implemented. Typed storage for these eight switches now mirrors native saves and backfills missing records. Checkout and offline bootstrap now resolve the linked switches with a legacy fallback. Idle layout refresh and a disconnected Chromium restart on v16 are verified through focused tests and the local restart script. Five printing switches share the reviewed save flow and use a separate migration flag for existing records. Catalog & Performance adds seven switches and three integer fields with independent migration and next-load application. Stock & Barcode adds nine switches and a camera mode selector with native stock policy fallback on drift. Customers & Credit adds five switches plus Allow Partial Payment with joint review and preservation of legacy flag combinations. Payments & Currency adds ten switches and two scoped link selectors. Fresh installs and upgrades fill missing payment currency fields. Sales & Pricing adds 14 switches, two percentage inputs and two cost policy selectors. Returns & Orders adds ten switches and a day count. The return deadline follows the server’s profile-first policy, including same-day returns. Offline & Recovery adds six switches, two durations and a stale cache selector. The disconnected restart test now compares all nine offline values. Another 39 controls cover cash, purchasing, delivery, staff, gift cards, dashboard, branding, precision, receipt printing and customer display. Four legacy switches cover invoice mode, closing amounts, cashback and customer credit. Invoice mode changes require closed shifts. The 132 scalar fields have reviewed saving and grouped migration. Six app lists now support reviewed changes on the native profile, including currency permissions and print rules. Per-method currency overrides preserve native payment row identity, defaults and return flags. Separate reviews cover five site policies, user language and theme, browser printer and selector preferences and scoped layout resets. The native form links to its exact setup and has a reversible compact view. Verified client certificates support per-terminal QZ overrides. The read-only retirement report compares linked and native values. Database fields remain required for validation, synchronization and fallback. Mirrored optional editors collapse by default. Settings Center explains locks, filters editable rows and validates up to 28 ERPNext profile fields and five browser shortcut assignments. Demo offline restart matched 132 controls, six lists, payment rows and shift. Repeat parity checks on each merchant site before retirement. |

## Release 2 · Wholesale

| ID | Done | Status | Owner | Scope and acceptance checks |
| --- | --- | --- | --- | --- |
| POS-08 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Customer credit summary.** Show authorized outstanding, overdue, available credit and last payment with company/currency context. Reuse ERPNext for balances and credit-limit enforcement. Distinguish unknown, zero and stale values. Verify multiple companies, currency mismatch, access restrictions and offline behavior. |
| POS-09 | [ ] | In review | [Active implementation](https://github.com/defendicon/POS-Awesome-V15/commit/00340a8bab6f691c1636ad7ba11889d0021c4dc0) | **Last sold rate for the selected customer.** Extend authorized item sales history with a customer-specific reference, including invoice date, sold UOM and currency. Keep the current rate governed by price lists and existing override permissions. Verify returns, canceled invoices, alternate UOM, currency and company isolation. |

## Release 3 · Purchasing, reporting and store operations

| ID | Done | Status | Owner | Scope and acceptance checks |
| --- | --- | --- | --- | --- |
| POS-12 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Partial purchasing and receiving.** Surface ordered, received and remaining quantities, supplier price history and linked documents. Verify split receipts, unit conversions, cancellations, receiving permission and that invoice/payment records are created only when requested. |
| POS-13 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Reorder visibility.** Combine warehouse stock and open purchase quantities to suggest what to reorder. Show why each item appears and let a buyer review proposed purchase lines. Test multi-warehouse/company isolation and avoid duplicate replenishment suggestions for already-open POs. Depends on POS-12. |
| POS-14 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Owner dashboard actions.** Surface stuck sales, overdue receivables, cash differences and low stock, and link each result to the appropriate record or worklist. Add salesman-wise performance where the underlying invoice data supports it. Verify branch/company and supervisor margin visibility against report source totals. Depends on POS-05 and POS-13. |
| POS-15 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **WhatsApp invoice sharing.** Share the official receipt after a cashier confirms the recipient and content. Keep the number editable with consent, use test recipients in validation, and check pending offline invoice, retry and mobile/desktop behavior. Depends on POS-03. |
| POS-16 | [ ] | In review | [#3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168) | **Terminal setup and shortcuts.** Provide guided profile verification for barcode scanner, printer, cash drawer, catalog, opening shift and offline readiness. Make shortcut customization discoverable and prevent key conflicts. Reuse existing profile brand, configuration and permissions. Depends on POS-02 and POS-03. |

## Regression checklist

Use the same POS Profile when comparing before and after. For any affected workflow, check company, warehouse, stock, customer price list, UOM, taxes, discounts, payment method, submitted invoice, receipt, offline cache and reports together. Use the existing [feature contracts](FEATURE_CONTRACTS.md) and [verification guide](TESTING_AND_VERIFICATION.md).

- Confirm existing browser, cashier and supervisor permissions for any new display or action.
- For offline tests, retain original invoice request identity and verify server submission before reporting success.
- Record a command or artifact that demonstrates each completed check. Keep unit results, local smoke results and real transaction results distinct.
- Keep actual merchant/customer data and device credentials out of PRs, logs and screenshots.

## Progress evidence

| ID | Evidence | Remaining before Done |
| --- | --- | --- |
| POS-01 | The local ERPNext v16 benchmark with 1,000 eligible items measured unlocked-grid p95 at 11.57 s and stock and pricing readiness p95 at 16.64 s. The catalog progress timeout did not fire. Cached barcode p95 was 19.9 ms and fresh server search p95 was 667.6 ms. Cashier confirmation p95 was 2,014.2 ms on the first run and 1,605.5 ms on the repeat, against the 2,000 ms gate. All 16 test invoices were confirmed and canceled. See [v16 checkout evidence](evidence/pos-01/README.md). | Repeat the cashier timing matrix on a physical terminal and representative merchant catalog. Record local lookup separately from visible-cart timing and investigate the cash confirmation variance. |
| POS-02 | Live v16 test exercised the Counter Grid keyboard flow at desktop width, tablet-width cart preservation, and Classic Card View with customer, UOM, rate, PO reference and due date. See [layout evidence](evidence/pos-02/README.md). | Review the layout changes and fixture evidence. |
| POS-03 | Live browser preview and reprint used the same submitted USD 10 invoice. ERPNext still held exactly one submitted invoice after two previews. An automated QZ timeout check verified explicit retry uses that same invoice. The live split-tender receipt matched ERPNext allocations and tax and discount totals. See [receipt evidence](evidence/pos-03/README.md). | The user confirmed working physical printing and QZ testing on 2026-12-14. Review that merchant acceptance alongside the automated timeout/reprint evidence; Cloud did not independently operate the printer. |
| POS-04 | Invoice Sync uses cashier-facing status labels and shows request identity. The dialog distinguishes storage loading and read failures from an empty queue. | Review and run the live fault/reconnect matrix in POS-05. |
| POS-05 | Live v16 verification covered response loss with concurrent retries from separate authenticated sessions and offline enqueue across a full Chromium restart. Each case produced one submitted invoice with the original request ID, posting time and amounts. Concurrent retry preserved one stock movement and one cash GL posting. Stock and credit-limit conflicts stayed visible in Invoice Sync under the original request ID without a submitted invoice. See [offline replay evidence](evidence/pos-05/README.md). | Review the live replay evidence. |
| POS-06 | Scoped lookup and stale-response rejection covered by regression tests. | Review and merge. |
| POS-06B | Standalone Counter Grid balance is implemented. The native v16 matrix reconciled USD 25 and EUR 20 balances to separate companies and withheld the other company from an ordinary restricted cashier; the frontend regression covers unavailable/zero and stale responses. See [credit matrix](evidence/pos-08/README.md). | Review the evidence and existing balance presentation. |
| POS-09 | Native v16 submitted invoices verified customer/company isolation, exact UOM, cancelled invoices, returns and preserved sold currency. See [last sold rate evidence](evidence/pos-09/README.md). | Review the acceptance evidence; POS Invoice cross-source selection retains its existing unit coverage. |
| POS-07 | The live v16 cashier flow submitted a USD 11 credit sale with a seven-day due date. Two cash Payment Entries cleared the outstanding balance from USD 11 to USD 10 to USD 0. A mismatched company and a locked terminal returned HTTP 403 with no Payment Entry and no change to outstanding. The POS-05 replay check covers an over-limit credit sale, and 50 payment-processing and customer backend unit tests passed. See [credit and collections evidence](evidence/pos-07/README.md). | Review the live credit and collections evidence. |
| POS-08 | Added the company-scoped on-demand credit summary. See [customer credit summary evidence](evidence/pos-08/README.md). | Separate USD/EUR companies and an assigned ordinary cashier with Company User Permissions passed the native rolled-back matrix. Review [the follow-up evidence](evidence/pos-08/README.md). |
| POS-12 | Live v16 backend check verified a split receipt with alternate UOM, disabled receiving permission, reversal and no invoice or payment on receipt-only actions. See [partial receiving evidence](evidence/pos-12/README.md). | Review the live split receipt and browser evidence. |

Completed checks in this delivery:

- [x] Implement and test customer lookup across profile cache initialization and switching.
- [x] Implement and test clear invoice queue loading and error states.
- [x] Pass the frontend unit suite (1,303 tests), lint, production build, and Chrome 109 CSS audit.
- [x] Verify partial credit payment allocation and the resulting customer balance in the local ERPNext v16 database.


### 2026-12-14 acceptance follow-up

The user confirmed physical printing and QZ testing are working. This is merchant
acceptance, separate from Cloud's browser and simulated timeout tests. POS-03 is
ready for review rather than blocked on access to physical hardware.

The reproducible native credit/history matrix now covers two companies,
restricted cashier reads, payment allocation and last sold rates. POS-06B,
POS-08 and POS-09 move to In review; they remain unchecked until the changes land
on `stage-develop`. POS-10 (collections worklist) and POS-11 (customer ledger) are on hold outside the active release. Merchant-terminal benchmark repetition in POS-01
remains separate from the completed local fixture checks.


### Store operations verification

- POS-13 uses the ERPNext Bin ordered quantity, which includes unreceived purchase and subcontract quantities in stock units. A local v16 transaction with target 10, stock 2 and inbound 3 suggested 5. A second warehouse with stock 1 and inbound 9 was omitted, as was a warehouse belonging to another company. The existing report covers items with Bin records and displays a limited set of ranked results.
- POS-14 uses the authorized dashboard profile filter. A rollback-only v16 fixture returned a cash difference of −100, overdue balance of 100 and allocated sales of 60 on 100 net at 60%. Records for a different profile and company were excluded. These were synthetic records, not a live accounting cycle. No margin fields are added. Overdue links are read-only shortcuts to ERPNext records.
- POS-15 [WhatsApp receipts](WHATSAPP_RECEIPTS.md) uses the customer's saved mobile or a one-time alternate number. A local v16 rollback fixture verified customer precedence and an unchanged Customer after alternate selection. Provider requests were mocked. Test actual delivery with an approved template and opted-in recipient before rollout.
- POS-16 reuses checkout health and shortcut assignments. Chromium received a test code with an Enter suffix while item search stayed empty. Confirm actual printer, drawer and scanner operation at each register.

Focused checks for PR #3168 passed with 98 Vitest cases, 16 Python cases, a production frontend build, Chrome 109 CSS audit and asset verification. The original Chromium handoff used a simulated invoice and PDF. It checked the download, reviewed number and encoded chat link, then changed the number at mobile width and verified that consent reset. No WhatsApp message was sent.
