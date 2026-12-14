# POS-03 receipt verification

Physical printer verification is **Blocked** in [draft PR #3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168).

## Browser receipt and reprint

On the disposable Frappe 16.65.0 and ERPNext 16.63.0 Bench at POS Awesome revision `e6b04caf`, headless Chromium 145 used the synthetic 1,000-item catalog and the limited-search Counter Grid profile. The profile allowed Print Last Invoice and opened the receipt in a new tab. Browser preview was selected in the profile.

1. Add the stocked USD 10 item from Counter Grid, open Pay, select Cash, and submit.
2. Find the submitted Sales Invoice by the original client request ID. Confirm its total and submitted status.
3. Use **Menu → Print Last Invoice** twice, closing the preview between attempts. Both previews opened the same Sales Invoice through ERPNext printview and showed the item code and USD 10 amount.
4. Count submitted Sales Invoices for the original request ID. Exactly one remained after both previews. Cancel the fixture invoice and any warm-up invoices. The fixture company had zero submitted Sales Invoices remaining.

## QZ timeout regression

The focused test in `frontend/tests/useLastInvoicePrinting.spec.ts` simulates an ambiguous QZ timeout and declines browser fallback. It verifies that the submitted invoice stays selected, the failed attempt does not automatically use browser print, and an explicit reprint targets the same invoice. The focused print and payment suite passed 44 checks.

## Split tender, tax and discount

On the same v16 Bench at revision `5b1f0d1a`, the synthetic Counter Grid profile used a 10% tax-exclusive template, Cash and a test card tender, and a receipt format that lists invoice payment rows. Standard ERPNext print format hides those rows.

The cashier scanned the USD 10 item, entered a USD 1.10 additional discount, and paid USD 4.00 cash plus USD 5.90 card. The submitted invoice and the browser preview for that invoice both showed USD 0.90 tax and a USD 9.90 total, with both allocations. The test invoice was canceled.

The first automated run combined focusing and filling the unlocked card field in one Playwright action. The focus handler filled USD 5.90 while Playwright was entering the same amount. The field contained `5.905.90` before blur, and normalization produced USD 5.91. That attempt reached ERPNext's change-account validation.

On revision `c7db2b6d`, entering USD 4.00 cash and focusing the unlocked card field without editing it produced USD 5.90. The sale submitted at USD 9.90 with zero overpayment, and the browser receipt matched both ERPNext allocations. A repeat focused the card field, selected its value, and replaced it using keyboard input. The exact allocations and receipt passed again. Both test invoices were canceled. For automation, focus the tender field and assert its automatic value before sending any input.

ERPNext stored USD 1.00 on the tax row before discount and USD 0.90 after discount. Raw ESC/POS receipts now use the after-discount amount for that row when it is available on a discounted invoice. The regression test checks the tax line, discount, total, and both tenders. Live QZ Tray delivery and timeout recovery require a connected receipt printer on a QZ-enabled terminal. The Cloud environment has no QZ Tray service or exposed USB printer. At revision `1a4e4bf2`, the six focused print suites passed 23 checks for browser and offline receipts, QZ availability, and explicit retry after timeout.


## Merchant hardware acceptance — 2026-12-14

The user confirmed that physical printing and QZ testing are working on their
terminal. Treat this as user-reported hardware acceptance. Cloud's separate
evidence above covers browser previews, split-tender totals and simulated QZ
timeout/reprint identity. No printer model, terminal build, or hardware traces
were supplied; this note does not invent those details or claim an independent
Cloud printer run.
