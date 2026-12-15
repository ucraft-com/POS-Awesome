# Settings field map

Generated design inventory. No site values are read and no migration is run.

Counts: `{"entries": 238, "by_scope": {"personal": 7, "setup": 182, "terminal": 9, "app": 31, "company": 9}, "fixture_profile_custom_fields": 138, "fixture_profile_inputs": 123, "profile_custom_inputs_including_patches": 138}`

Defaults below are declarations, not merchant values. Blank/undefined is not an instruction to reset a live value.

## General & Branding

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `Preference.language` | My language | Select | personal | User.language |
| `POS Profile.company` | Company | Link | setup | POS Profile |
| `POS Profile.company_address` | Company Address | Link | setup | POS Profile |
| `POS Profile.country` | Country | Read Only | setup | POS Profile |
| `POS Profile.disabled` | Disabled | Check | setup | POS Profile |
| `POS Profile.posa_brand_logo` | Brand Logo | Attach Image | setup | POS Awesome Profile Settings |
| `POS Profile.posa_brand_name` | Brand Name | Data | setup | POS Awesome Profile Settings |
| `POS Profile.posa_brand_short_name` | Brand Short Name | Data | setup | POS Awesome Profile Settings |
| `POS Profile.posa_default_country` | Default Country | Link | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_custom_branding` | Enable Custom Branding | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_language` | POS Language | Select | setup | POS Awesome Profile Settings |
| `POS Profile.posa_ui_template` | POS Interface | Select | setup | POS Awesome Profile Settings |

## Layout & Appearance

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `Preference.action_buttons` | Sale action button arrangement | Table | personal | Existing scoped preference adapter |
| `Preference.invoice_cards` | Invoice card arrangement | Table | personal | Existing scoped preference adapter |
| `Preference.item_columns` | Item table columns and widths | Table | personal | Existing scoped preference adapter |
| `Preference.selector_view` | Catalog view preference | Select | personal | Existing scoped preference adapter |
| `Preference.theme` | Theme | Select | personal | Existing scoped preference adapter |
| `POS Profile.action_on_new_invoice` | Action on New Invoice | Select | setup | POS Profile |
| `POS Profile.auto_add_item_to_cart` | Automatically Add Filtered Item To Cart | Check | setup | POS Profile |
| `POS Profile.hide_images` | Hide Images | Check | setup | POS Profile |
| `POS Profile.posa_decimal_precision` | Decimal Precision | Select | setup | POS Awesome Profile Settings |
| `POS Profile.posa_default_card_view` | Default Card View | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_display_additional_notes` | Display Additional Notes | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_display_discount_amount` | Display Discount Amount | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_display_discount_percentage` | Display Discount % | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_display_item_code` | Display Item Code | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_focus_cart_qty_after_item_add` | Focus Cart Qty After Item Add | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_input_qty` | Use QTY Input | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_new_line` | Allow add New Items on New Line | Check | setup | POS Awesome Profile Settings |
| `Preference.keyboard_shortcuts` | Keyboard shortcuts | Table | terminal | Browser localStorage (posa.register.shortcuts.v1) |

## Sales & Pricing

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Settings.invoice_fields` | POS Additional Fields | Table | app | POS Settings |
| `POS Settings.invoice_type` | Invoice Type Created via POS Screen | Select | app | POS Settings |
| `POS Settings.pos_search_fields` | POS Search Fields | Table | app | POS Settings |
| `POS Settings.post_change_gl_entries` | Create Ledger Entries for Change Amount | Check | app | POS Settings |
| `Selling Settings.customer_group` | Default Customer Group | Link | app | Selling Settings |
| `Selling Settings.selling_price_list` | Default Price List | Link | app | Selling Settings |
| `Selling Settings.territory` | Default Territory | Link | app | Selling Settings |
| `Selling Settings.validate_selling_price` | Validate selling price for Item against purchase or valuation rate | Check | app | Selling Settings |
| `POS Profile.allow_discount_change` | Allow User to Edit Discount | Check | setup | POS Profile |
| `POS Profile.allow_rate_change` | Allow User to Edit Rate | Check | setup | POS Profile |
| `POS Profile.apply_discount_on` | Apply Discount On | Select | setup | POS Profile |
| `POS Profile.create_pos_invoice_instead_of_sales_invoice` | Create POS Invoice instead of Sales Invoice | Check | setup | POS Awesome Profile Settings |
| `POS Profile.currency` | Currency | Link | setup | POS Profile |
| `POS Profile.disable_rounded_total` | Disable Rounded Total | Check | setup | POS Profile |
| `POS Profile.ignore_pricing_rule` | Ignore Pricing Rule | Check | setup | POS Profile |
| `POS Profile.posa_allow_change_posting_date` | Allow Change Posting Date | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_line_item_name_override` | Allow Line Item Name Override | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_price_list_rate_change` | Allow Price List Rate Change | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_user_to_edit_additional_discount` | Allow user to edit Additional Discount | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_user_to_edit_item_discount` | Allow User to Edit Item Discount | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_user_to_edit_rate` | Allow user to edit Rate | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_zero_rated_items` | Allow Zero Rated Items | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allowed_selling_price_lists` | Allowed Selling Price Lists | Table | setup | POS Awesome Profile Settings |
| `POS Profile.posa_apply_customer_discount` | Apply Customer Discount | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_below_cost_action` | Below Cost Action | Select | setup | POS Awesome Profile Settings |
| `POS Profile.posa_display_authorization_code` | Display Authorization Code | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_below_cost_guard` | Prevent Sales Below Cost Floor | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_price_list_dropdown` | Enable Price List Dropdown | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_force_price_from_customer_price_list` | Force Price from Customer Price List | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_max_discount_allowed` | Max Discount Percentage Allowed | Float | setup | POS Awesome Profile Settings |
| `POS Profile.posa_minimum_margin_percentage` | Minimum Margin Percentage | Percent | setup | POS Awesome Profile Settings |
| `POS Profile.posa_missing_cost_action` | Missing Cost Action | Select | setup | POS Awesome Profile Settings |
| `POS Profile.posa_tax_inclusive` | Tax Inclusive | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_use_percentage_discount` | Use Percentage Discount | Check | setup | POS Awesome Profile Settings |
| `POS Profile.selling_price_list` | Price List | Link | setup | POS Profile |
| `POS Profile.tax_category` | Tax Category | Link | setup | POS Profile |
| `POS Profile.taxes_and_charges` | Taxes and Charges | Link | setup | POS Profile |

## Returns & Orders

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Settings.posa_enable_return_validity` | Enable Return Validity | Check | app | POS Awesome Settings |
| `POS Settings.posa_return_validity_days` | Return Validity Days | Int | app | POS Awesome Settings |
| `POS Profile.custom_allow_create_quotation` | Allow Create Quotation | Check | setup | POS Awesome Profile Settings |
| `POS Profile.custom_allow_select_sales_order` | Allow Select Sales Order | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_free_batch_return` | Allow Free Batch Return | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_item_exchange` | Allow Item Exchange | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_return` | Allow Return | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_return_without_invoice` | Allow Return Without Invoice | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_sales_order` | Allow Create Sales Order | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_create_only_sales_order` | Create Only Sales Order | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_default_sales_order` | Default Sales Order | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_return_validity` | Enable Return Validity | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_return_validity_days` | Return Validity Days | Int | setup | POS Awesome Profile Settings |

## Customers & Credit

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Profile.customer` | Customer | Link | setup | POS Profile |
| `POS Profile.customer_groups` | Customer Groups | Table | setup | POS Profile |
| `POS Profile.posa_allow_credit_sale` | Allow Credit Sale | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_customer_purchase_order` | Allow Customer Purchase Order | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_duplicate_customer_names` | Allow Duplicate Customer Names | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_fetch_coupon` | Auto Fetch Coupon Gifts | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_show_customer_balance` | Show Customer Balance | Check | setup | POS Awesome Profile Settings |

## Payments & Currency

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Payment Method.posa_default_payment_currency` | Default Payment Currency | Link | setup | POS Awesome Profile Settings: currency defaults keyed by canonical payment method |
| `POS Profile.allow_partial_payment` | Allow Partial Payment | Check | setup | POS Profile |
| `POS Profile.payments` | Payment Methods | Table | setup | POS Profile |
| `POS Profile.posa_allow_make_new_payments` | Allow Make New Payments | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_manual_payment_exchange_rate` | Allow Manual Payment Exchange Rate | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_mpesa_reconcile_payments` | Allow Mpesa Reconcile Payments | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_multi_currency` | Allow Multi Currency in POS | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_partial_payment` | Allow Partial Payment | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_payment_currency_selection` | Allow Payment Currency Selection | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_reconcile_payments` | Allow Reconcile Payments | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_write_off_change` | Allow Write Off Change | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allowed_currencies` | Allowed POS Currencies | Table | setup | POS Awesome Profile Settings |
| `POS Profile.posa_cash_mode_of_payment` | Cash Mode of Payment | Link | setup | POS Awesome Profile Settings |
| `POS Profile.posa_default_payment_currency` | Default Payment Currency | Link | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_multi_currency_change` | Enable Multi-Currency Change Helper | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_multi_currency_payments` | Enable Multi-Currency Payments | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_use_pos_awesome_payments` | Use POS Awesome Payments | Check | setup | POS Awesome Profile Settings |
| `POS Profile.set_grand_total_to_default_mop` | Set Grand Total to Default Payment Method | Check | setup | POS Profile |
| `POS Profile.use_cashback` | Use Cashback | Check | setup | POS Awesome Profile Settings |
| `POS Profile.use_customer_credit` | Use Customer Credit | Check | setup | POS Awesome Profile Settings |

## Cash Management

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Profile.posa_allow_cancel_submitted_cash_movement` | Allow Cancel Submitted Cash Movement | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_cash_deposit` | Allow Cash Deposit | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_delete_cancelled_cash_movement` | Allow Delete Cancelled Cash Movement | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_pos_expense` | Allow POS Expense | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_source_account_override` | Allow Source Account Selection | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allowed_expense_accounts` | Allowed POS Expense Accounts | Table | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allowed_source_accounts` | Allowed POS Source Accounts | Table | setup | POS Awesome Profile Settings |
| `POS Profile.posa_back_office_cash_account` | Back Office Cash Account | Link | setup | POS Awesome Profile Settings |
| `POS Profile.posa_cash_movement_max_amount` | Cash Movement Max Amount | Currency | setup | POS Awesome Profile Settings |
| `POS Profile.posa_default_expense_account` | Default POS Expense Account | Link | setup | POS Awesome Profile Settings |
| `POS Profile.posa_default_source_account` | Default POS Source Account | Link | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_cash_movement` | Enable Cash Movement | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_require_cash_movement_remarks` | Require Cash Movement Remarks | Check | setup | POS Awesome Profile Settings |

## Stock & Barcode

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `Scale Barcode Settings.item_code_starting_digit` | Item code starting position | Int | app | Scale Barcode Settings |
| `Scale Barcode Settings.item_code_total_digits` | Item code digits | Int | app | Scale Barcode Settings |
| `Scale Barcode Settings.no_of_prefix_characters` | Prefix length | Int | app | Scale Barcode Settings |
| `Scale Barcode Settings.prefix` | Prefix | Data | app | Scale Barcode Settings |
| `Scale Barcode Settings.prefix_included_or_not` | Prefix included in barcode | Check | app | Scale Barcode Settings |
| `Scale Barcode Settings.price_decimals` | Price decimals | Int | app | Scale Barcode Settings |
| `Scale Barcode Settings.price_included_in_barcode_or_not` | Price included in barcode | Check | app | Scale Barcode Settings |
| `Scale Barcode Settings.price_starting_digit` | Price starting position | Int | app | Scale Barcode Settings |
| `Scale Barcode Settings.price_total_digit` | Price digits | Int | app | Scale Barcode Settings |
| `Scale Barcode Settings.weight_decimals` | Weight decimals | Int | app | Scale Barcode Settings |
| `Scale Barcode Settings.weight_starting_digit` | Weight starting position | Int | app | Scale Barcode Settings |
| `Scale Barcode Settings.weight_total_digits` | Weight digits | Int | app | Scale Barcode Settings |
| `Stock Settings.allow_negative_stock` | Allow negative stock | Check | app | Stock Settings |
| `Stock Settings.stock_uom` | Default Stock UOM | Link | app | Stock Settings |
| `Stock Settings.valuation_method` | Default Valuation Method | Select | app | Stock Settings |
| `POS Profile.hide_unavailable_items` | Hide Unavailable Items | Check | setup | POS Profile |
| `POS Profile.item_groups` | Item Groups | Table | setup | POS Profile |
| `POS Profile.posa_allow_item_quick_edit` | Allow Item Quick Edit | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_auto_set_batch` | Auto Set Batch | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_block_sale_beyond_available_qty` | Block Sale Beyond Available Qty | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_camera_scan_type` | Camera Scan Type | Select | setup | POS Awesome Profile Settings |
| `POS Profile.posa_display_items_in_stock` | Hide Unavailable Items | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_camera_scanning` | Enable Camera Scanning | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_hide_variants_items` | Hide Variants Items | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_search_batch_no` | Search by Batch Number | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_search_serial_no` | Search by Serial Number | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_show_template_items` | Show Template Items | Check | setup | POS Awesome Profile Settings |
| `POS Profile.update_stock` | Update Stock | Check | setup | POS Profile |
| `POS Profile.validate_stock_on_save` | Validate Stock on Save | Check | setup | POS Profile |
| `POS Profile.warehouse` | Warehouse | Link | setup | POS Profile |

## Catalog & Performance

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Profile.posa_fast_counter_mode` | Fast Counter Mode | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_fast_counter_positive_stock_only` | Fast Counter Positive Stock Only | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_force_reload_items` | Force Reload Items | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_force_server_items` | Fetch Items Directly from Server | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_hot_catalog_limit` | Hot Catalog Limit | Int | setup | POS Awesome Profile Settings |
| `POS Profile.posa_search_limit` | Search Limit Number | Int | setup | POS Awesome Profile Settings |
| `POS Profile.posa_server_cache_duration` | Server Cache Duration | Int | setup | POS Awesome Profile Settings |
| `POS Profile.posa_smart_reload_mode` | Smart Reload Mode | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_use_server_cache` | Use Server Cache | Check | setup | POS Awesome Profile Settings |
| `POS Profile.pose_use_limit_search` | Use Limit Search | Check | setup | POS Awesome Profile Settings |

## Offline & Recovery

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Profile.posa_allow_delete` | Auto Delete Draft Invoice | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_delete_offline_invoice` | Allow Delete Offline Invoice | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_offline_customer_credit` | Allow Customer Credit Redemption Offline | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_offline_sale_without_stock_verification` | Allow Offline Sale Without Stock Verification | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_submissions_in_background_job` | Allow Submissions in background job | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_local_storage` | Use Browser Local Storage | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_offline_cache_max_age_hours` | Offline Cache Maximum Age (Hours) | Float | setup | POS Awesome Profile Settings |
| `POS Profile.posa_offline_cashier_access_hours` | Offline Cashier Access Duration (Hours) | Int | setup | POS Awesome Profile Settings |
| `POS Profile.posa_offline_stale_cache_action` | Offline Stale Cache Action | Select | setup | POS Awesome Profile Settings |

## Purchasing & Delivery

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Profile.posa_allow_create_purchase_items` | Allow Create Items from POS | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_create_purchase_suppliers` | Allow Create Suppliers from POS | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_purchase_order` | Allow Purchase Order | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_purchase_receipt` | Allow Receive Stock from POS | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_auto_set_delivery_charges` | Auto Set Delivery Charges | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_use_delivery_charges` | Use Delivery Charges | Check | setup | POS Awesome Profile Settings |

## Printing & Displays

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Profile.letter_head` | Letter Head | Link | setup | POS Profile |
| `POS Profile.posa_allow_print_draft_invoices` | Allow Print Draft Invoices | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_print_last_invoice` | Allow Print Last Invoice | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_allow_select_print_format_in_payments` | Allow Select Print Format in Payments | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_auto_open_customer_display` | Auto Open Customer Display | Check | setup | POS Awesome Profile Settings + optional Terminal Settings override |
| `POS Profile.posa_enable_customer_display` | Enable Customer Display | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_print_audit` | Enable Print Audit | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_open_print_in_new_tab` | Open Print in New Tab | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_print_format_rules` | Print Format Rules | Table | setup | POS Awesome Profile Settings |
| `POS Profile.posa_qz_printer_name` | QZ Tray Printer Name | Data | setup | POS Awesome Profile Settings + optional Terminal Settings override |
| `POS Profile.posa_raw_print_width` | Raw Receipt Width | Int | setup | POS Awesome Profile Settings + optional Terminal Settings override |
| `POS Profile.posa_raw_printing` | Use Raw Receipt Printing | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_show_custom_name_marker_on_print` | Show Custom Name Marker On Print | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_silent_print` | Use QZ Tray for Silent Print | Check | setup | POS Awesome Profile Settings |
| `POS Profile.print_format` | Print Format | Link | setup | POS Profile |
| `POS Profile.print_receipt_on_order_complete` | Print Receipt on Order Complete | Check | setup | POS Profile |
| `POS Profile.select_print_heading` | Print Heading | Link | setup | POS Profile |
| `POS Profile.tc_name` | Terms and Conditions | Link | setup | POS Profile |
| `Preference.selected_printer` | Printer for this terminal | Data | terminal | POS Awesome Terminal |

## Staff & Shifts

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Profile.applicable_for_users` | Applicable for Users | Table | setup | POS Profile |
| `POS Profile.hide_expected_amount` | Hide Expected Amount | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_hide_closing_shift` | Hide Close Shift | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_sales_persons` | Allowed Sales Persons | Table | setup | POS Awesome Profile Settings |

## Gift Cards

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Profile.posa_allow_supervisor_manage_gift_cards` | Allow Supervisor Gift Card Management | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_gift_card_liability_account` | Gift Card Liability Account | Link | setup | POS Awesome Profile Settings |
| `POS Profile.posa_use_gift_cards` | Use Gift Cards | Check | setup | POS Awesome Profile Settings |

## Reports & Dashboard

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `POS Settings.posa_dashboard_default_scope` | Dashboard Default Scope | Select | app | POS Awesome Settings |
| `POS Settings.posa_dashboard_low_stock_alert_threshold` | Dashboard Low Stock Alert Threshold | Int | app | POS Awesome Settings |
| `POS Settings.posa_enable_awesome_dashboard_global` | Enable Awesome Dashboard | Check | app | POS Awesome Settings |
| `POS Profile.posa_allow_company_dashboard_scope` | Enable Company-Wide Dashboard Scope | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_enable_awesome_dashboard` | Enable Awesome Dashboard | Check | setup | POS Awesome Profile Settings |
| `POS Profile.posa_low_stock_alert_threshold` | Low Stock Alert Threshold | Int | setup | POS Awesome Profile Settings |
| `POS Profile.project` | Project | Link | setup | POS Profile |
| `POS Profile.utm_campaign` | Campaign | Link | setup | POS Profile |
| `POS Profile.utm_medium` | Medium | Link | setup | POS Profile |
| `POS Profile.utm_source` | Source | Link | setup | POS Profile |

## Accounting & Taxes

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `Accounts Settings.add_taxes_from_item_tax_template` | Automatically add Taxes and Charges from Item Tax Template | Check | app | Accounts Settings |
| `Accounts Settings.automatically_fetch_payment_terms` | Automatically fetch Payment Terms from Order/Quotation | Check | app | Accounts Settings |
| `Accounts Settings.credit_controller` | Role allowed to bypass credit limit | Link | app | Accounts Settings |
| `Company.cost_center` | Default Cost Center | Link | company | Company |
| `Company.country` | Country | Link | company | Company |
| `Company.default_bank_account` | Default Bank Account | Link | company | Company |
| `Company.default_cash_account` | Default Cash Account | Link | company | Company |
| `Company.default_currency` | Default Currency | Link | company | Company |
| `Company.default_expense_account` | Default Cost of Goods Sold Account | Link | company | Company |
| `Company.default_income_account` | Default Income Account | Link | company | Company |
| `Company.default_payable_account` | Default Payable Account | Link | company | Company |
| `Company.default_receivable_account` | Default Receivable Account | Link | company | Company |
| `POS Profile.account_for_change_amount` | Account for Change Amount | Link | setup | POS Profile |
| `POS Profile.cost_center` | Cost Center | Link | setup | POS Profile |
| `POS Profile.expense_account` | Expense Account | Link | setup | POS Profile |
| `POS Profile.income_account` | Income Account | Link | setup | POS Profile |
| `POS Profile.write_off_account` | Write Off Account | Link | setup | POS Profile |
| `POS Profile.write_off_cost_center` | Write Off Cost Center | Link | setup | POS Profile |
| `POS Profile.write_off_limit` | Write Off Limit | Currency | setup | POS Profile |

## Tools & Diagnostics

| Existing field / source | Label | Type | Scope | Proposed owner |
| --- | --- | --- | --- | --- |
| `Action.cashier_pin` | Manage my cashier PIN | Action | personal | No settings value |
| `Action.clear_cache` | Clear cache | Action | terminal | No settings value |
| `Action.diagnostics` | Offline diagnostics | Action | terminal | No settings value |
| `Action.open_display` | Open customer display | Action | terminal | No settings value |
| `Action.rebuild_data` | Rebuild offline data | Action | terminal | No settings value |
| `Action.refresh_data` | Refresh offline data | Action | terminal | No settings value |
| `Action.safe_refresh` | Safe Refresh | Action | terminal | No settings value |
| `Action.test_print` | Printer connection and test print | Action | terminal | No settings value |
