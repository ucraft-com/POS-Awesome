# POS Awesome Settings Center — field map and screen proposal

Status: design and reviewed layout editing are in [draft PR #3168](https://github.com/defendicon/POS-Awesome-V15/pull/3168). Up to 132 settings now have typed per-profile storage in compatibility mode. The available controls depend on installed fields, permissions and profile configuration.

## Open Settings Center

In **POS Awesome** Home, select **POS Awesome Settings** beside **POS Awesome App**. The direct v16 route is `/desk/posapp/settings`. Choose a company and selling setup. Sales & Pricing opens with price lists and rates first. Overview lists categories and search spans all authorized scopes.

Sections use two columns when the settings panel has at least 720 CSS pixels of usable width. Narrower panels show one column. Use **Back to POS** to return to checkout. With unsaved changes, discard the draft or open **Review changes** first.

**Save changes** keeps the center open. **Save & Return to POS** waits for a successful save, then opens checkout in the same tab. Online checkout reloads the active shift and profile from the server. Editing a different setup does not switch the active shift. Other open registers can pick up layout switches when idle. Finish any current sale before reloading those registers for other changes. Interface language changes require a page reload.

Each editable switch sits beside the setting name and shows **On** or **Off**. A highlighted row with a **Changed** badge marks an unsaved edit. Toggle it back to remove that edit, or choose **Review changes** to check all pending values before saving. A plain status badge without a switch indicates a read-only value.

**POS Awesome Profile Settings** is the read-only storage record. Its **Open Settings Center** button opens the associated selling setup. After upgrading, run site migration and rebuild POS Awesome assets. The one-time workspace patch adds the missing shortcut and layout block while retaining existing cards and custom links.

## Why some settings have no editor

Select **Editable only** to hide view-only rows. Turn the filter off to see the reason alongside a locked value and use **Open original form** where available. Save or discard a draft before switching between storage groups.

- **ERPNext ·** identifies a native POS Profile control. A similarly named POS Awesome switch can control a different workflow. The native editor covers up to 28 fields, depending on installed metadata, permissions and available linked records. Native saves run through POS Profile validation.
- Close all shifts for this profile before changing the invoice type, warehouse or accounting defaults. Warehouse selection also requires stock updates. A linked field needs eligible, readable choices, including the current selection.
- Company, global accounting and other controls outside the reviewed list stay with their original forms. A custom field rule or an unresolved migration mismatch can also block editing. Settings Center access alone does not grant write access.
- On the disposable v16 Demo Counter with an open shift, 159 of 206 server rows were editable, up from 141. Browser preferences are counted separately. Offline restart matched 132 profile controls, six lists, payment rows and the opening shift.

## Current implementation

The app now exposes `/app/posapp/settings` from a Workspace shortcut and the POS navigation menu. The Vue route uses a separate lightweight layout, so configuration does not start checkout, require an opening shift or initialize its cart/sync workflows. Both legacy `/app/posapp` and Frappe v16 `/desk/<shell>/posapp` router bases preserve the settings subroute.

`api/settings.py` and `settings/service.py` provide a shared permission-filtered projection over current owners. The generated `settings/registry.json` contains registered source fields/categories, not copied defaults or merchant values. Installed metadata supplies labels, types and actual values. Missing fields are explicitly unavailable, native field-level permissions are respected, and table projection excludes passwords, hidden fields, virtual fields and unreadable columns. Scale barcode configuration opens its existing named-rule list. Child payment currency defaults remain inside their canonical native payment rows.

**Settings Center access** requires Administrator, System Manager or **POS Awesome Settings Manager**. After migration, assign the dedicated role in **User → Roles** only to selected managers and reload Desk. The role does not grant POS page access, POS Profile assignment, document or field permissions. Keep the user's normal POS roles, company access and profile assignment. Native write permission is required to save. Site policies and verified terminal registration remain restricted to Administrator or System Manager with the required permissions.

The drawer footer opens **Quick Tools**. Cashiers can refresh offline data, inspect diagnostics, manage their PIN, toggle the theme and sign out. Clear Cache and Rebuild Offline Data require an online manager check and a matching unlocked cashier. The same restriction applies to the network status panel. Use separate Frappe accounts for staff. Switching cashier PINs does not change the signed-in Desk account or its native ERPNext permissions.

The authorized profile list respects permission queries; the selected profile/company is revalidated for every read. Profiles, current values and API errors remain in component memory. Context changes, connection loss and unmount invalidate old responses; reconnect refetches unless a local draft needs review. Native forms open in a separate tab under their own permissions.

Under **Layout & Appearance**, managers with native profile and field write permission can change item code visibility, discount percentage and amount visibility, additional notes, cart quantity focus, default card view, quantity input and the option to add items on a new line. Edit switches, choose **Review changes**, verify the setup and old/new values, then save or discard. A draft locks the setup selector and refresh button. An idle checkout picks up changes on its next layout check or when it reloads the profile. After a revision conflict, record your intended changes, discard, refresh and review the current values before reapplying.

Under **Catalog & Performance**, managers can review Fast Counter, positive-stock filtering, server fetching and caching, limited search, force reload and Smart Reload Mode. The editor also accepts whole numbers for hot catalog size, search limit and cache duration in minutes. Dependent settings can be prepared while their parent switch is off. A full profile load picks up the changes. The existing hot catalog uses a default for zero and clamps positive sizes to 100–10,000. Zero keeps the existing search and cache fallback behavior. Saving does not trigger a reload or flush Redis. Smart Reload Mode is stored for compatibility and has no dedicated runtime handler in this checkout.

Cash Management, Purchasing & Delivery, Staff, Gift Cards, Reports, General, precision, receipt printing and customer display add another 39 controls. Each group has an independent migration marker. Existing account selections are filtered by company, account type, permissions and the profile’s configured lists. Cash deposits need different source and destination accounts. Gift cards require a liability account when enabled. Upload logos through File and select a readable public image in the center. Printer names are stored as text. Saving does not contact QZ or print a receipt.

The POST endpoint accepts only installed, editable fields with the expected types, dependencies and allowed values. It rechecks authorization and the snapshot revision, saves the original POS Profile through Frappe and adds a timeline comment in the same transaction. The Settings Center does not clear offline data or push new values into active carts. Native prices, taxes, warehouses and payments keep their original owners. Maintenance actions stay separate from configuration saves.

Under **Printing & Displays**, the same review can include permission to print the last invoice, print drafts, select a payment print format, open printing in a new tab and show the custom name marker. Review lists each category and its old/new values. Printing changes take effect on the next full profile load. Idle refresh continues to update only the eight layout switches. Managers can edit print rules by customer group. Available formats match the current invoice type.

**Invoice type and legacy switches** cover Use Cashback, Use Customer Credit, Hide Expected Amount and Create POS Invoice instead of Sales Invoice. Invoice type is read-only while this profile has an open submitted shift. Sync pending invoices on all registers first. Clear incompatible print rules and disable exchanges before switching to POS Invoice. Reload each register and verify the new invoice formats. The server cannot inspect unsynced browser queues on other devices.

**Profile lists** use the same review and save as the other controls. The six editors cover source and expense accounts, permitted currencies and their uses, selling price lists, sales persons and print rules. Each list stays on the profile. The server preserves matching child IDs and rejects duplicate keys, unknown columns and unauthorized choices. Sites with extra or restricted columns use the original form. Clearing a list can broaden access or restore defaults. Review that change carefully. Save currency mode changes before changing price lists.

### From a saved POS Profile

Open **POS Awesome → Settings Center** to load that exact selling setup. Unknown or unauthorized profile links show an error. For authorized managers, verified mirrored fields (including locked switches), the six POS Awesome lists and their empty section headings collapse after a successful settings read. **Show migrated settings** restores them until refresh. The toggle preserves ERPNext controls, unrelated custom fields and incomplete mandatory inputs. No stored values or schema change. A migration conflict keeps the original controls visible. Save unsaved edits before switching views.

### Personal and browser preferences

My preferences uses the authenticated Frappe user for language and Desk theme. The server never accepts a target username. A separate review can restore invoice cards, view-specific action buttons and invoice or item-table column order and widths for this user and selling setup in this browser. A switched cashier's layout is separate. Use Customize in POS for drag-and-drop editing.

This browser manages the existing shared item selector flags and saved QZ printer name. Each storage key has its own review. A changed value in another tab requires a refresh. Clearing a printer restores the existing print-path fallback on reload. Saving does not connect QZ, send a print job, change certificates, or grant terminal access. Settings are specific to the browser origin and are not a trusted device registration.

#### Optional registered terminal

After migration, a System Manager with profile write access can select **Registered terminal** on a verified client. Enter a name and the exact QZ printer, enable the override and review the change. Disable it to restore the previous selection rules. Each registration covers one site, company, POS Profile and certificate public key. Rotating the key requires a new registration. Revoking a lost device's certificate at the TLS terminator prevents further use. This preference grants no POS permissions.

Provision a separate client certificate per register. Use a non-exportable hardware key where hardware identity is required. A copied software key gives the same identity. The server relies on the TLS terminator for certificate chain, validity and revocation checks. The QZ signing certificate serves a different purpose.

- With a trusted WSGI TLS server, provide server variables `SSL_CLIENT_VERIFY=SUCCESS` and `SSL_CLIENT_CERT` containing the verified PEM certificate.
- With a reverse proxy, restrict backend access to the proxy, configure a private random secret of at least 32 characters in site configuration as `posa_terminal_proxy_token`, and overwrite all three headers on every request. Set `X-Posa-Proxy-Token` from that secret, `X-Posa-Client-Verify` from the TLS verification result and `X-Posa-Client-Cert` from the URL-escaped verified PEM. Strip incoming client copies and exclude these headers from logs. Never put the secret in frontend configuration.
- Reload Desk after provisioning. Automatic online QZ jobs on verified clients resolve the enabled printer before profile and browser defaults. Explicit printer choices win. An online lookup error stops automatic selection. Offline receipts use the existing local path. A client without verified TLS keeps its existing preferences and skips this lookup.

#### Legacy field audit

Run `bench --site SITE execute posawesome.posawesome.settings.preflight.retirement_report` as Administrator. This compares the 132 scalar fields on every profile, including disabled profiles, against the groups usable by checkout. It reports field names and issue codes without returning setting values. Investigate missing groups, incompatible metadata or differing values before changing storage. Even a clean comparison leaves field removal blocked while native validation, profile synchronization and older clients use these fields. Six profile lists and ERPNext payment rows remain native.


### Site-wide policies

System Managers with POS Settings read, write and field access can review five site defaults. The dedicated save endpoint rejects profile drafts and checks the current revision before saving the singleton through ERPNext. Profile return validity has priority. The dashboard now honors the global switch, the default scope within existing permissions and the fallback stock threshold. Check existing global values before deployment, especially if the dashboard was previously disabled there. Missing dashboard defaults are seeded without replacing saved zeroes.

## Migration preflight

For all groups, run `bench --site SITE execute posawesome.posawesome.settings.preflight.profile_report` as Administrator. Empty issue dictionaries indicate compatible profile values.

From Bench, run `bench --site SITE execute posawesome.posawesome.settings.preflight.layout_report` as Administrator. This read-only command lists all eight switches for each setup, including disabled profiles. It keeps zero values and reports missing, incompatible, unset or invalid fields separately. Review issues before migrating. It does not create records, change checkout defaults or validate other settings categories.

For printing, use `bench --site SITE execute posawesome.posawesome.settings.preflight.printing_report`. Older linked records have an unset printing migration flag. The upgrade copies the five existing values together, then marks this group initialized in the same save. Until then, checkout reads native print values. This prevents new database column defaults from disabling existing options. A missing or incompatible print group falls back independently of layout.

Run `bench --site SITE execute posawesome.posawesome.settings.preflight.catalog_report` to inspect the ten catalog values before migration. The catalog group has its own migration flag. An incomplete or invalid group keeps using native values until corrected and copied.

Under **Stock & Barcode**, managers can change quick edit, automatic batch selection, blocking sales above available quantity, unavailable item visibility, camera scanning and mode, template and variant visibility, batch search and serial search. Camera mode accepts only QR Code, Barcode or Both. Quick edit still requires the existing supervisor permissions. Hiding variants affects item searches even when templates are hidden. Reload the profile after the sale to pick up changes. Server checks use current profile values immediately. Warehouse, ERPNext stock policies, item groups and scale barcode rules stay on their original forms.

Run `bench --site SITE execute posawesome.posawesome.settings.preflight.stock_report` to inspect the group. A separate migration marker prevents existing records from applying new column defaults. If a field is missing or a scan mode is unsupported, checkout continues to use the native group.

Under **Customers & Credit**, managers can review customer balance visibility, credit sales, customer purchase orders, duplicate customer names and the compatibility setting for coupon gifts. Auto Fetch Coupon Gifts has no automatic fetch handler in this version. ERPNext retains the default customer, customer groups, balances and credit limits.

**Allow Partial Payment** stays in **Payments & Currency**. A single draft can include both settings. When changing either switch, Settings Center requires partial payment to be on for credit sales. The native form uses this dependency for visibility. Checkout checks the credit flag directly. Migration and unrelated edits preserve existing combinations. Nothing turns on automatically.

Run `bench --site SITE execute posawesome.posawesome.settings.preflight.customers_report` to inspect the six values. They migrate together under their own marker. Server checks use the saved profile immediately. Reload registers after finishing active sales.

Under **Payments & Currency**, managers can review POS Awesome Payments, payment creation, reconciliation, M-Pesa reconciliation, write-off change, multi-currency pricing, multi-currency payments, currency selection, manual exchange rates and multi-currency change. Allow Partial Payment remains in the customer migration group. Enabling a parent can activate existing options. Review the dependent values before saving.

Cash Mode of Payment lists enabled cash modes from the profile. Default Payment Currency lists enabled currencies allowed for payment, falling back to profile and company currencies when no payment currencies are specified. Both selectors respect read permissions and allow clearing the override. If there are no eligible choices or an existing value is outside them, use the original form. **Default currency by payment method** edits only the currency override on each existing payment row. Clearing it restores the profile fallback. The server checks row order, method, permissions and allowed currencies and preserves native IDs, defaults and return flags. Adding or removing methods and changing ERPNext's partial payment setting remain on the original form.

Run `bench --site SITE execute posawesome.posawesome.settings.preflight.payments_report` to check the 12 payment fields. A one-time upgrade patch and a fresh-install hook create missing native payment currency fields using the existing definitions. They skip existing definitions. A separate migration marker protects the payment group until all fields are copied. Saving settings does not post payments or reconcile entries.

Under **Sales & Pricing**, managers can review 18 POS Awesome controls including cashier rate and discount permissions, price list selection, customer pricing, posting date, item name overrides, zero rates, tax inclusion, authorization code visibility and below-cost policies. Allowed selling price lists follow the same currency and selling filters as checkout. ERPNext price lists, taxes, discount basis and pricing rules retain their original owners. Apply Customer Discount is stored for compatibility and has no automatic handler in this version.

Maximum discount accepts 0 to 100%. Zero leaves the additional discount uncapped by this setting. Minimum margin is the percentage added to the buying floor and can exceed 100%. Both accept up to nine decimal places. Existing values are copied without clamping. Below Cost Action accepts Block, POS Supervisor Override or Warning Only. Missing Cost Action accepts Allow or Block. Review policies before enabling the guard.

Run `bench --site SITE execute posawesome.posawesome.settings.preflight.sales_report` to check the sales group. An incomplete group keeps using the native profile. Complete a sale before reloading the register. Server-side checks use the saved profile immediately.

Under **Returns & Orders**, managers can edit returns, returns without an invoice, free batch returns, exchanges, return validity and days, sales order creation and selection, order-only mode, the default order mode and quotation creation. To enable exchange, use Sales Invoice mode and enable returns in the same draft or an earlier save. Exchange remains online only. Turning off returns leaves the stored exchange preference dormant.

Profile validity takes precedence when enabled. Zero days means the posting date. If the profile switch is off, checkout uses the global POS Settings policy, including its day count. The global controls stay read-only here. Existing invoice deadlines are preserved. Return days must fit the supported calendar.

Run `bench --site SITE execute posawesome.posawesome.settings.preflight.returns_report` to inspect the 11 profile values. Migration copies them together and sets an independent marker. Missing or conflicting values leave the native group in effect.

Under **Offline & Recovery**, review browser local storage, background submission, automatic draft deletion, manual offline invoice deletion, offline customer credit, sales without local stock verification, cache age, stale cache action and cashier access duration. Saving does not run Safe Refresh, clear a cache, submit an invoice or delete queued work. Server stock and credit checks still run at sync. Disconnected terminals can spend the same cached balance.

Cashier access accepts 1–168 whole hours and takes effect the next time access is prepared online. Cache age accepts fractional hours. Zero uses 24 hours. Choose Warn or Block for stale cache. A full profile reload updates the register after the sale. A disconnected restart uses the last cached values.

Run `bench --site SITE execute posawesome.posawesome.settings.preflight.offline_report` to inspect the nine settings. Migration sets an independent marker after copying the full group. Missing or conflicting values leave native offline permissions in effect.

## Profile storage in compatibility mode

Back up the site before running `bench --site SITE migrate`. After fixture sync on installation and after migration, POS Awesome copies validated scalar profile settings to one **POS Awesome Profile Settings** record per profile. It includes disabled profiles and preserves explicit zero values. Viewing Settings Center never creates a record.

Normal profile saves and reviewed settings changes update the linked record in the same transaction. Direct edits to the linked document are blocked. Removing a profile removes its linked record. Shift creation and resume, active profile lookup and Settings Center resolve migrated groups from the linked record. Missing records, incomplete profile metadata or invalid groups fall back to the original profile as a group. If valid copies disagree, Settings Center displays the linked values and pauses editing until a manager reconciles the difference. Checkout and offline bootstrap use native values for conflicting groups except the original layout, printing and catalog groups, which keep linked precedence.

The full opening response carries the resolved fields under their legacy names. Offline restart uses that cached profile. Background sync only patches binary layout fields on the same user’s unchanged opening, company, profile and revision. A different revision needs a full opening refresh. A settings save advances the profile modification timestamp. It does not rewrite active carts or queued invoices. No additional browser request or IndexedDB schema upgrade is required.

### Idle refresh and offline restart

The visible checkout checks for layout changes every two minutes and on window focus or reconnect, with a ten-second throttle. The server resolves the signed-in user's open shift and applies native profile permissions. The client checks for an empty, idle register before requesting and before applying the result. It skips payment, exchange, pending document loads and active overlays. A replaced opening, changed user, mismatched shift or incomplete flag set leaves the current layout intact. Only the eight switches are copied to the active profile and cached opening. The original full profile revision remains unchanged until a full reload.

From frontend, run `node scripts/verify-layout-restart.mjs` with Playwright Chromium, a disposable local pos.localhost site and an open shift. Supply POSA_BENCH_PORT (default 18080), POSA_SMOKE_USER (default Administrator) and POSA_SMOKE_PASSWORD through the environment. The script compares the scoped layout endpoint to the opening response, closes Chromium, shuts down its local proxy and launches the same browser profile offline on /desk/posawesome/posapp/pos. It compares all 132 scalar controls, six lists, payment rows and the opening shift against the online response. Unset links and optional text may be absent. It also checks that the idle layout response excludes all controls outside the eight layout flags. The server behind the proxy stays running.

To rerun the copy and see results, run `bench --site SITE execute posawesome.posawesome.settings.storage.backfill_layout`. This command creates missing records. It reports upgraded records as `updated`, matching records as `unchanged`, incomplete source data as `skipped`, and divergent records as `conflict`. It never overwrites a divergent record. Investigate conflicts against the profile and change history before making further layout edits. Direct SQL or `db.set_value` bypasses document hooks.

For rollback, restore the previous application revision and restart workers. The original profile fields are intact. Keep the linked records for comparison before upgrading again. Restore a matching site backup if a full schema rollback is needed.

Verification commands for this phase:

```bash
# Bench environment Python, from the repository:
python -m unittest posawesome.posawesome.settings.test_service posawesome.posawesome.settings.test_preflight posawesome.posawesome.settings.test_storage posawesome.posawesome.settings.test_runtime
# Bench environment Python, from its sites directory, disposable pos.localhost site:
python /workspace/POS-Awesome-V15/scripts/verification/settings_center_v16.py
# Frontend:
yarn test:unit tests/settingsCenter.spec.ts tests/settingsPreferences.spec.ts tests/loaderPathNormalization.spec.ts tests/routerLoading.spec.ts
yarn build
# With a disposable manager session supplied using existing smoke authentication variables:
POSA_SETTINGS_E2E=1 yarn playwright test tests/e2e/settings-center-live.spec.ts --workers=1
```

[Live desktop](screenshots/live-desktop.png) and [live mobile](screenshots/live-mobile.png) show the disposable v16 site. Playwright checks cover the workspace and profile shortcuts and editing at 1440, 768 and 390 pixels. The tests check switch proximity, verify that only the selected switch changes, and discard drafts without saving.

The native v16 acceptance check verifies exact scalar values, a stable projection revision, save and rollback, stale revision and invalid field rejection, company mismatch rejection and Guest/cashier denial. It creates one disposable cashier User and rolls back its fixture writes. The local fixture exposed 181 current fields; installed versions and permissions determine the count on other sites.

Open [the interactive screen](prototype.html) in a browser. It works locally without a server. Start with Sales & Pricing, try a change, review it, then switch the preview role or selling setup. Reload resets the sample configuration. The page uses demo names and declared defaults; it never reads merchant values, writes browser storage or calls ERPNext.

- [Desktop screen](screenshots/desktop.png)
- [Mobile screen](screenshots/mobile-390.png)
- [Review changes screen](screenshots/review-changes.png)
- [Readable field map](settings-map.md), [spreadsheet CSV](settings-map.csv), [complete JSON metadata](settings-map.json)

## What the map covers

The inventory contains **238 entries across 17 categories**. This includes eight operations and eight preference/adaptor entries, including the optional registered printer and browser keyboard shortcuts.

| Proposed scope | Entries | Meaning |
| --- | ---: | --- |
| Selling setup | 182 | Selected POS Profile and its app configuration |
| App/site | 31 | Existing global settings and shared rule libraries |
| Company | 9 | Selected company's native accounting/default configuration |
| Terminal | 8 | Device-related configuration and operations; identity required for new overrides |
| Personal | 8 | Current user's preferences and account operations |

The fixture declares 138 POS Profile custom fields, including 15 presentation fields and 123 inputs. Selected patches add inputs absent from the fixture; together they define **138 POS Profile custom input fields**. Those two counts of 138 mean different things. Presentation fields are retained separately in JSON, rather than presented as settings.

The generator also inventories selected native ERPNext configuration, global dashboard controls, scale barcode rule fields, POS Payment Method default currency metadata, existing preference adapters and maintenance actions. This is a source-backed baseline. Site-added Custom Fields, Property Setters, installed app extensions and dynamic consumers still require a live, authorized metadata inventory before migration.

Each entry identifies its current field/owner, declared default, type, options, dependencies, intended scope/storage, edit capability, application timing, migration rule and static consumer examples. Static text references are navigation aids, not evidence that a setting is exercised at runtime. A missing declared default remains unknown; it is never converted into a reset instruction.

Native metadata is pinned in `erpnext-core-snapshot.json` to ERPNext revision `316a03a7b660b672b40f23c75c920128a924669e` (local v16.63 source). The reported merchant version was v16.29. The implementation must check installed metadata and capabilities rather than assume every field in this snapshot exists on every v16 site.

## Screen layout and navigation

Entry points: **POS Awesome Workspace → Settings** and **POS menu → Settings** open the same center. An authorized manager can configure it without opening a cashier shift. Initial company and selling setup follow the current authorized context; other contexts are listed only when the user can access them.

```text
POS Awesome / Administration                 Settings Center
Company [ … ]   Selling setup [ … ]   Scope [ … ]
───────────────────────────────────────────────────────────
Categories         Search all settings [ … ]
                   Category title + scope
Overview           ┌ Section: Price lists & rates ────────┐
General            │ Setting / help / scope      Control │
Layout             │ Setting / help / scope      Control │
Sales & Pricing    └─────────────────────────────────────┘
…                  Other collapsible sections
───────────────────────────────────────────────────────────
Unsaved changes                    Discard   Review changes
```

Desktop uses a category sidebar and a scrolling content pane with a stable review footer. Mobile replaces the sidebar with a category selector. Company/setup controls wrap, setting labels wrap, and controls keep their own space. The sidebar and content scroll independently. Category changes retain the draft; company, setup or role changes require resolving a dirty draft.

The 17 categories are General & Branding; Layout & Appearance; Sales & Pricing; Returns & Orders; Customers & Credit; Payments & Currency; Cash Management; Stock & Barcode; Catalog & Performance; Offline & Recovery; Purchasing & Delivery; Printing & Displays; Staff & Shifts; Gift Cards; Reports & Dashboard; Accounting & Taxes; Tools & Diagnostics.

Sales & Pricing is subdivided into Price lists & rates, Discounts, Cost protection, and Invoice options. Other categories initially group their controls together; implementation can refine sections from the shared registry without creating another configuration source.

Every row shows its scope. Native ERPNext configuration appears in a linked configuration section. Search spans all categories/scopes and retains each result's scope badge. Table settings open a child-row editor; scale barcode fields require selecting an individual named rule. Their values are not singleton global fields.

Review shows old → new, exact context and when a change takes effect. Saving configuration must never execute Safe Refresh, clear caches, submit invoices, test printing or reset a PIN. These remain separate, authorized operations under Tools & Diagnostics.

## Storage and ownership

A dedicated screen does not mean one global document containing every value.

| Owner | Proposed responsibility |
| --- | --- |
| Native POS Profile | Company, warehouse, price list, native payment rows, taxes, users and other ERPNext-owned behavior remain authoritative here |
| New `POS Awesome Profile Settings` | Typed app-owned controls, one record linked uniquely to a POS Profile; UI calls this a Selling setup |
| `POS Awesome Settings` / existing global owners | Genuine site-wide app policies only; retain current owner until its migration is explicitly implemented |
| Company / Accounts / Selling / Stock / POS Settings | Native global and company values keep their existing documents, validation and permissions |
| Existing preference services | Preserve existing browser/user/profile key scopes; native language remains `User.language` |
| Optional Terminal Settings | Verified client certificate registration and online QZ overrides with profile and browser fallback |

The target-storage column is a proposal, not a declaration that these DocTypes already exist. Start with a UI/service adapter over current storage before relocating fields. Keep typed business fields and shared validation; avoid a free-form JSON settings bag that bypasses permissions or invoices' business rules.

Use a shared metadata registry for labels, categories, types, scopes, dependencies and API allowlists. Generate views and client types from it. Server-side business validation remains authoritative. Adding an app-owned setting should normally involve its schema/registry and consumers, rather than another patch to native POS Profile layout.

Native and app fields overlap for rate editing, discount editing, hiding unavailable stock, partial payment, return validity and invoice document type. The JSON identifies these groups. Trace current frontend/backend consumers and effective precedence before presenting one consolidated control. Never combine distinct rules with an arbitrary OR, maximum or default. The prototype marks linked native policies as requiring review.

Preserve legacy field names such as `pose_use_limit_search` behind compatibility adapters. Preserve native payment-row identity and relationships; only the app-specific per-method default currency mapping is a relocation candidate. Tender amounts/currencies on invoices are transaction data and stay outside settings migration.

No company inheritance is introduced for legacy setup values. Future override behavior needs an explicit inherit state: `false`, `0`, empty text and an absent override are distinct. Snapshot and compare actual saved values before any migration.

## Permissions, offline behavior and safe saving

System Manager can administer app-wide configuration subject to native document permissions. The POS Awesome Settings Manager role allows authorized selling setups to be managed. A cashier assignment alone does not grant configuration access. Cashiers see their own preferences and permitted operations. Preview roles demonstrate this separation; they do not implement server authorization.

Live endpoints must derive allowed contexts server-side and enforce both the app capability and underlying document permissions. Return only authorized values. Do not send PIN hashes, credentials or private QZ signing keys through a settings registry or browser response.

A live save must validate a field allowlist and expected configuration revision, recheck authorization, validate all affected owners, then persist the group atomically in one server transaction. A conflict must request reload/review rather than silently overwrite another manager's changes. Record who changed which values and keep a readable history. Do not allow partial multi-document saves through independent frontend requests.

Financial and transaction-affecting changes apply to the next sale/relevant operation. An active cart and queued offline invoice retain their captured values and original request identity. A settings save must not recalculate or resubmit existing invoices. Configuration revision invalidates the relevant scoped cache; prerequisite refresh happens while idle. Audit frontend stores, backend profile readers, IndexedDB, workers and replay adapters together before changing the authoritative source. Offline settings edits should be disabled initially; cached configuration remains readable with an explicit stale/offline state.

## Explicit design gates

- **Terminal identity** requires a trusted TLS deployment and unique keys. See Optional registered terminal above.
- **Keyboard shortcuts** under **This browser** apply to all profiles on this browser origin. Swap keys between actions in one review. Each of F2, F6, F7, F9 and F12 must appear exactly once. F4 switches cashiers and F8 locks the register. Both stay fixed.
- **Native version differences:** inventory installed fields and native validation on the supported v16 range before enabling editors.
- **Duplicate policies:** document effective precedence and acceptance cases before merging controls.
- **Preference scope:** audit current keys. Labels such as personal preference must not silently convert a browser/profile preference into a global user value.

## Implementation order and acceptance

1. **Registry and compatibility service.** Complete runtime inventory/consumer tracing, capability checks and effective configuration tests. Establish a single frontend/backend read contract over current owners. Existing POS flows produce identical configuration before/after.
2. **Workspace route and read-only center.** Reuse the map/layout, authorized company/setup selection, search, scope badges and native deep links. Verify manager/cashier and cross-company isolation without requiring an opening shift.
3. **Validated editing and review.** Add scoped allowlisted save, optimistic revisions, permission checks, history and child editors. Verify false/zero/blank values, conflicts, invalid combinations and transaction rollback.
4. **Move app-owned setup settings.** Add the linked typed DocType, dry-run per-profile report, idempotent migration and compatibility adapters for all readers. Compare effective values for every profile. Preserve old fields during the compatibility period and document rollback; no early deletion.
5. **Cache/offline integration and regression.** Verify next-sale application, idle refresh, response loss, replay identity, older cached configuration, native invoices, taxes, price rules, discounts, UOM, credit, stock, payments, receipts and reports together.
6. **Terminal and personal refinements.** Implement only after identity/scope decisions; test printer fallback, device switching and shortcut collisions. Remove old UI fields only after compatibility and rollback requirements are satisfied.

These phases precede the next collections feature. Physical printer/QZ acceptance was reported complete by the user; a future settings relocation still needs a focused regression against those existing paths.

## Reproduce and verify this design

```bash
python scripts/design/build_settings_map.py
python scripts/design/build_settings_map.py --check
# In the configured frontend environment, with Playwright Chromium installed:
cd frontend
yarn playwright test tests/e2e/settings-center-design.spec.ts --workers=1
```

The generator statically parses literal fixture/patch declarations; it never imports or executes a patch. The HTML embeds the generated inventory and has no external runtime dependencies. Edit `prototype.template.html`, then regenerate; do not edit generated artifacts directly.

Validation: six Playwright checks passed, covering context drafts, role restrictions, preview-only saving, separate maintenance actions, explicit zero, cancelled context switches and widths 320/390/768. Desktop and mobile screenshots were inspected. Generator reproducibility, Python lint/format and frontend test lint are recorded with the PR commit. These checks validate the design artifact, not a production configuration migration. The read-only implementation additionally runs the production build and native checks described above; no merchant database migration is included.

## Reference implementations reviewed

These informed the comparison; their storage models are not compatibility promises for this app.

- [ERPNext POS Profile](https://github.com/frappe/erpnext/tree/316a03a7b660b672b40f23c75c920128a924669e/erpnext/accounts/doctype/pos_profile): native ownership and validation.
- [POSNext](https://github.com/BrainWise-DEV/POSNext/tree/2ae8f0193d0f2accf345819468c0c3ec4463c62c): app configuration alongside ERPNext profiles.
- [XPOS](https://github.com/kodlyft/xpos/tree/b1dfc07fa76d), [URY](https://github.com/ury-erp/ury/tree/79215b29d216), [KLiK](https://github.com/Beveren-Software-Inc/KLiK_PoS/tree/7e81455f0695): app/setup configuration and operational UI patterns. Links pin the reviewed snapshots; verify current upstream independently.
- [TailPOS](https://github.com/bailabs/tailpos): legacy historical comparison only, not a v16 implementation reference.
