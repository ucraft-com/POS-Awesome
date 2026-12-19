# POS-02 retail and wholesale layouts

For retail, select **POS Awesome Counter Grid** as the POS Profile UI template. F2 focuses the scan field and F9 opens payment. The payment screen displays the Submit & Print key binding. Counter Grid is available at widths of 1024 pixels and above.

For wholesale, select **Classic** and enable **Default Card View** on the POS Profile. Enable customer purchase orders and credit sales where those operations are authorized. The catalog opens in Card View and cashiers can switch it to List. The cart exposes customer, UOM and rate. UOM is selected by default for Card View profiles when the browser has no saved cart-column preferences. Payment exposes the PO reference and, for a credit sale, due date. The same Card View default applies when Counter Grid falls back to Classic below 1024 pixels. On a compact viewport, use Browse and Cart to switch between the catalog and invoice.

On the disposable v16 site, Chromium used widths of 1280, 1024 and 1000 pixels with the same profile. A two-unit cart survived the switch from Counter Grid to Classic. The test checked the cash tender and print shortcut in Counter Grid, then customer, UOM, rate, PO reference and the seven-day due-date preset in Classic. It canceled payment without submitting a sale.

Use the disposable v16 fixture and authentication in the [POS-01 evidence](../pos-01/README.md). Set `POSA_COUNTER_GRID_PRESETS_E2E=1` in addition to the usual fixture settings.

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'wholesale details' --workers=1
```

## Controls in narrow cards

Customer, delivery, currency and posting controls use the card's available width to wrap columns. The balance amount and Credit summary action can wrap within their column. The live check enables the optional cards and checks column overlap at 220, 320, 440 and 620 pixels. The posting card also checks LTR and RTL and a long currency amount.

Run with `POSA_CARD_WRAP_E2E=1` and the same fixture settings.

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'posting controls wrap' --workers=1
```

The compact-height follow-up aligns cards to their content height and lets the balance use the full control row. The width test also checks that the posting controls stay below 160 pixels high at 620 pixels wide and that the balance and Credit summary share a line. The LTR/RTL width checks, 24 focused unit tests, production build and Chrome 109 CSS audit passed.

## Item-only scrolling

At desktop widths, when Invoice Items is the last card and at least 160 pixels
remain below the header cards, it fills the remaining space and its table owns
vertical scrolling. Customer and Posting/Price List stay above it. Layout editing,
custom orders placing another card after Items, and smaller viewports retain
section scrolling so controls remain reachable.

The live v16 check used 1280 and 1000 pixel widths (Counter Grid and compact
Classic Cart), injected temporary table overflow, and verified both header cards
stayed still while the table scrolled. Resizing to 600 pixels released the bounded
pane, and resizing back restored it. No invoice was submitted. Run with
`POSA_ITEMS_SCROLL_E2E=1` and the usual fixture settings:

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'invoice items scroll' --workers=1
```

The live item-scroll check, 11 invoice layout unit tests, ESLint, production
build/type checking and Chrome 109 CSS audit passed for this follow-up.


## Matching header cards

The latest header layout uses the tallest content in each flex row to align card
bottoms. It does not impose a minimum header height. At card widths up to 600px,
Customer and Type use separate full-width rows with an 8px gap, using the extra
space for fields rather than a blank area below a single row. Above 600px the
existing side-by-side field layout remains. Explicit saved card widths and
profile-controlled optional cards retain their existing behavior.

The live geometry check uses Classic at 1920px, with Customer and Posting cards,
posting date, price list, balance and invoice type enabled. It measures equal
card widths/heights, stacked equal-width customer fields, and compact bottom
spacing in LTR and RTL. It restores the disposable POS Profile after the check.
Run with `POSA_CARD_ALIGN_E2E=1` and the usual fixture settings:

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'header cards align' --workers=1
```

Verification passed: 33 layout/workspace/button/column unit tests, affected-file
ESLint, TypeScript/production build and Chrome 109 CSS audit; live header
alignment in LTR/RTL, narrow-card wrapping, and item-only scrolling. This is a
presentation change; POS Profile visibility, saved widths, customer selection,
price-list resolution and invoice/payment/offline/print data remain on their
existing paths. Very narrow/custom card layouts still use the existing scroll
fallback when a usable items pane cannot fit.


## Counter Grid compact headers and single-Enter scans

Counter Grid opts into inline header controls independently of Classic. With two
automatic header cards, Customer uses five shares and Posting uses seven to fit
its extra controls; saved explicit widths remain unchanged. Customer/Type and
posting/date/balance controls use flex wrapping only when their available width
cannot fit a line. Classic keeps its stacked-field layout. The Counter Grid
outer Vuetify rows, including closed dialog wrappers, have zero margin so
negative gutters cannot move fields underneath the navbar; its height follows the available parent space.

Direct entry first uses existing exact catalog/hot indexes. On a cache miss, it
uses the existing scoped search (profile, warehouse, customer price list and item
filters), then resolves only exact code/barcode matches. Fuzzy names, ambiguous
matches, variants, batch/serial items and non-stock barcode UOMs retain selection;
stock review and the canonical item-add/pricing flow remain in place.

Enable `POSA_COUNTER_HEADER_SCAN_E2E=1` with the disposable fixture to check
1740/1280/1024px geometry and single-Enter barcode additions. The test temporarily
adds a barcode to its fixture item after startup, checks cached and newly mapped
barcodes without opening search, and restores the item/profile. No sale is
submitted.

```sh
yarn playwright test tests/e2e/counter-grid-performance.spec.ts --grep 'counter headers stay' --workers=1
```

Verification passed: 28 focused direct-entry/layout/visual unit tests, affected
ESLint, TypeScript/production build and Chrome 109 CSS audit. Classic card
alignment and independent item scrolling passed live. The final Counter Grid
check passed in 51.1 seconds with geometry assertions enabled at all three widths
and after both barcode additions. It confirms compact inline controls at 1740px,
no header overlap with the navbar, and no second search/Enter for either barcode.
