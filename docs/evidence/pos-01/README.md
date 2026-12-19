# POS-01 checkout benchmark

Status is **In review**. Owner is @defendicon. Review is in [draft PR #3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168). The benchmark change targets `stage-develop` at `f2310ea3`. See the [roadmap](../../POS_IMPROVEMENT_ROADMAP.md) for linked tasks and acceptance status.

## Reproduction

Use a disposable ERPNext v16 site and an authorized Counter Grid terminal. Assign a synthetic customer, a stocked item with a real test barcode and price, and a cash tender to the test POS Profile. Use separate profiles when changing settings between scenarios. For server search, enable limited search and supply distinct lowercase partial queries that avoid exact local matches and return the fixture item. For cached barcode, warm the catalog with the target barcode before collecting samples.

From `frontend`, set `POSA_COUNTER_GRID_PERF_E2E=1`, set the existing `POSA_SMOKE_BASE_URL` and authentication variables, then run:

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --workers=1
```

| Variable | Fixture input |
| --- | --- |
| `POSA_COUNTER_GRID_POS_PROFILE` | Test profile name |
| `POSA_COUNTER_GRID_PERF_ITEM` | Stocked test item code |
| `POSA_COUNTER_GRID_PERF_BARCODE` | Barcode for the same item |
| `POSA_COUNTER_GRID_PERF_SERVER_QUERIES` | Pipe-separated search terms, one per sample including two warm-ups |
| `POSA_COUNTER_GRID_PERF_CASH_METHOD` | Cash tender label, if explicitly selecting it |
| `POSA_COUNTER_GRID_PERF_RUNS` | Warm measured sample count per scenario |
| `POSA_COUNTER_GRID_PERF_COLD_RUNS` | Number of fresh browser contexts to measure, if enabled |

The server-search test correlates the visible result with the HTTP request for that query. The barcode test verifies exact direct entry and checks for catalog lookup requests. Its 100 ms gate measures from the Enter keydown to the first browser frame with a visible cart row. The report also retains the Playwright-observed duration, including test-driver overhead, for comparison with earlier runs. Cash submission records UI confirmation and later ERPNext ledger confirmation separately. The cash test cancels its verified submitted invoices after each sample. Cold-browser measurements reuse the signed-in, unlocked test terminal and start with an empty browser cache and origin storage. They report document navigation to an editable, unlocked Counter Grid and to visible stock and pricing readiness.

## Initial verification

The fixture used Frappe 16.65.0 and ERPNext 16.63.0, Chromium 156 headless at 1280 × 720, local HTTP on loopback, one synthetic USD item at USD 10, 100 units in the profile warehouse, and a one-item cart. Two warm-ups and six measured runs were requested per scenario. The diagnostic run reused one disposable profile and toggled fast-counter caching between the server and barcode attempts. Use separate profiles for the full acceptance matrix.

- **Live cashier, server search pending.** The dialog displayed the synthetic item, but Playwright did not observe a matching live lookup response within 10 seconds. No new server p95 is claimed. The roadmap retains the earlier 895 ms p95 result.
- **Live cashier, cached barcode and quantity pending.** Barcode lookup selected the synthetic item and quantity changed to 2 with the row total changing to USD 20. The terminal-lock dialog then intercepted Remove item and reported no enabled cashiers for the profile. The sample loop could not complete, so the cached p95 gate remains pending.
- **Live cashier, cash submission pending.** The terminal-lock scrim intercepted Pay before the first measured submission. No cashier submit-to-confirmation p95 is claimed. Cold-start timing also remains pending because the diagnostic starts included terminal setup or reloads.
- **Backend integration passed.** Scoped search returned the fixture at USD 10 and the ERPNext Bin confirmed 100 units in the profile warehouse. A separate ERPNext Sales Invoice integration submitted USD 10 cash at zero outstanding, verified a USD 10 cash ledger debit and one stock unit issued, then rolled back the transaction.
- **Unit tests passed.** 22 focused frontend checks for cash movement, offline cash, loader paths and cache key parity, and 21 backend checks for ERPNext compatibility, POS access and write guards.
- **Build passed.** Type check, production build, Chrome 109 CSS audit, asset manifest verification and the v16 site migration completed.

## Cashier recovery follow-up

- **Live reconnect passed.** Chromium started with connectivity probes unavailable and recorded the offline cashier-list load. After restoring connectivity, the browser received the assigned cashier from the live v16 endpoint without a page reload.
- **Backend integration passed.** The v16 HTTP cashier roster returned the first-use cashier with PIN length 0 and issued an offline grant for the enrolled fixture cashier. The response contained no framework message modal. Before the fix, the same profile produced two missing-PIN messages.
- **Cached barcode timing measured.** Six measured runs after two warm-ups on the single-item fixture made zero catalog lookup requests. Lookup p50/p95 was 134.9/238.3 ms. Enter through cart visibility was 210.5/313.6 ms, above the 100 ms p95 target. These timings include browser automation and keyboard selection.
- **Live cash passed.** Six measured one-item cash sales after two warm-ups. Cashier confirmation p50/p95 was 605.7/1,016.0 ms against the 2,000 ms gate. ERPNext confirmation p50/p95 was 621.3/1,031.6 ms. The cashier flow explicitly closed the payment-method refresh notice before reopening Pay and selected the configured cash tender. All eight invoices were confirmed by request ID and canceled after measurement. Receipt and QZ coverage remain under POS-03.
- **Unit and build passed.** 46 focused frontend tests and 48 backend tests passed. The production build and Chrome 109 CSS audit also passed. The reconnect tests cover keeping the terminal locked until an offline-verified cashier completes online PIN verification.

## Fast Counter direct-entry follow-up

- **Live cached barcode passed on the fixture.** All six measured scans after two warm-ups added the item directly without opening search or calling the catalog lookup API. Browser keydown-to-visible-cart p50/p95 was **15.3/19.6 ms**. The same run's Playwright-observed p50/p95 was **61.1/97.0 ms** with the unit suite idle. The first direct-entry run alongside the unit suite measured **137.7/252.8 ms** with the original automation timer. The earlier dialog-based p95 of **313.6 ms** used that original timer. A standalone timing for the lookup alone and validation on a representative catalog and physical terminal remain pending.
- **Live cash regression passed.** Six measured cash sales gave a cashier confirmation p95 of **1,035 ms** and ERPNext confirmation p95 of **1,056.8 ms**. The eight invoices, including warm-ups, were confirmed by request ID and canceled.
- **Tests and build passed.** 1,373 frontend unit tests and the production build passed. Focused checks included conflicting catalog matches, non-stock barcode UOM and stale customer scope. Direct entry continues through the existing cart add and stock handling.

## Server search and cold-browser follow-up

- **Fresh server-backed search passed.** On the same disposable v16 site with limited search and Fast Counter enabled, six measured lowercase partial queries after two warm-ups returned one row each. The benchmark matched every query to its live HTTP response. Result-ready p50/p95 was **97.0/107.5 ms** against the 2,000 ms gate. HTTP request p50/p95 was **27.7/35.7 ms**. A diagnostic run with Fast Counter disabled also passed at **102.7/114.0 ms** result-ready p50/p95. The fixture profile was returned to Fast Counter mode.
- **Cold-browser startup observed.** In six fresh Chromium contexts with cookies only, the browser-clock pass measured **22.81/23.01 s** p50/p95 to the unlocked grid and **22.84/23.02 s** to stock and pricing readiness. The server and authenticated shift were already running. A second run measured three fresh contexts with a single test-driver clock across navigation events. Unlocked-grid p50/p95 was **23.09/23.16 s**, and stock plus pricing readiness was **23.10/23.18 s**. All three recorded the `items.cache_bootstrap` and `ui.product_catalog_progress` timeouts, plus four main-frame navigation events. The product catalog grace period is 20 seconds. Investigate why that progress source reaches its deadline before optimizing startup. This is a one-item fixture baseline, with no cold-start target set in the roadmap.

## Cold catalog recovery after connectivity confirmation

On the local v16 Bench, a fresh Chromium context used an authenticated opening shift and a synthetic one-item Counter Grid profile. The trace started with server connectivity unconfirmed, blocked the realtime socket, and added 1.8 seconds to connectivity probes so profile initialization could finish first.

Before the fix, the item store finished with zero items after skipping its initial catalog request. It did not resume when the server came online, and the startup overlay cleared at **22.76 s** after the 20-second catalog progress timeout.

After the fix, connectivity confirmation resumed catalog initialization. The first trace fetched one item from the live catalog endpoint. In the next two traces, the retry found the item in the scoped cache after background sync populated it. Navigation to Counter Grid with the startup overlay gone took **7.32 s, 5.84 s, and 5.66 s**. The catalog progress timeout did not fire. The separate 250 ms cache grace still elapsed in these traces.

These samples isolate catalog startup under delayed connectivity on the synthetic fixture. The representative catalog and physical-terminal measurements, including cashier unlock and stock and pricing readiness, remain open.

## 1,000-item catalog benchmark

The local Frappe 16.65.0 and ERPNext 16.63.0 Bench ran POS Awesome commit `650ff4f1` with Chromium Headless Shell 145 at 1280 × 720 over loopback. The synthetic catalog contained 1,000 eligible and priced items, including 25 with positive warehouse stock. The barcode target had 100 units at USD 10. Cold start and barcode used the full-catalog Counter Grid profile with Fast Counter enabled. Tests ran serially with one worker.

| Measurement | Samples | p50 | p95 | Outcome |
| --- | ---: | ---: | ---: | --- |
| Cold browser to unlocked, editable grid | 3 | 7.85 s | 11.57 s | No 20-second catalog progress timeout |
| Cold browser to visible stock and pricing readiness | 3 | 11.93 s | 16.64 s | All runs reached both readiness indicators |
| Cached barcode Enter to visible cart row, browser clock | 6 | 15.7 ms | 19.9 ms | Passed the 100 ms target |
| Fresh server search to visible result | 6 | 467.6 ms | 667.6 ms | Passed the 2 s target |
| Cash submit to cashier confirmation, first run | 6 | 1,586.6 ms | 2,014.2 ms | Exceeded the 2 s target by 14.2 ms |
| Cash submit to ERPNext confirmation, first run | 6 | 1,691.3 ms | 2,201.0 ms | All invoices confirmed by request ID |
| Cash submit to cashier confirmation, repeat | 6 | 1,447.7 ms | 1,605.5 ms | Passed the 2 s target |
| Cash submit to ERPNext confirmation, repeat | 6 | 1,584.1 ms | 1,745.8 ms | All invoices confirmed by request ID |

Each cold sample started with authentication cookies and empty origin storage. All three recorded the 250 ms cache grace timeout. The six barcode samples followed two warm-ups and added the same stocked item directly with zero catalog lookup requests. The first warm-up also verified changing the quantity to two. Playwright-observed barcode-to-cart p95 was 408.4 ms, which includes driver overhead and differs from the browser-clock gate.

Server search used a separate Counter Grid profile with limited search and Fast Counter enabled, sharing the same catalog and warehouse. After two warm-ups, each distinct partial query matched its own live HTTP response and returned one visible result. HTTP request p50/p95 was 33.38/47.81 ms.

Cash used the limited-search profile and the same stocked item. All 16 invoices across the two runs, including warm-ups, were confirmed and canceled. In the slowest measured sample, dispatch took 200.5 ms, dispatch to response took 899.0 ms, and response to the focused empty cart took 914.7 ms. The response-to-cart interval includes the harness's UI assertions. The cash target passed on the repeat and was exceeded on the first run. Representative merchant catalog and physical-terminal coverage remain open.

## Roadmap dependencies

- **POS-03** remains open for browser and QZ receipts, split tender, totals, and retry without resubmission. Invoice confirmation and cancellation were exercised in the cash benchmark.
- **POS-05** remains pending POS-04 and real offline fault/replay coverage.
- **POS-07** remains pending POS-06 and the full live cashier credit and allocation matrix. The earlier backend partial-payment evidence still applies to that task.
- **POS-06B and POS-09** are already represented on `stage-develop` by commit `00340a8b`, merged in [PR #3169](https://github.com/defendicon/POS-Awesome-V15/pull/3169). Their remaining tracker acceptance checks still need their own evidence.
