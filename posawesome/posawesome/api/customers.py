# -*- coding: utf-8 -*-
# Copyright (c) 2020, Youssef Restom and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import json
import frappe
from frappe.utils import nowdate, flt, cstr, get_datetime
from frappe import _
from erpnext.accounts.doctype.loyalty_program.loyalty_program import (
    get_loyalty_program_details_with_points,
)
from frappe.utils.caching import redis_cache
from .utils import assert_pos_profile_write_allowed, fetch_sales_person_names
from .stored_value import get_stored_value_summary


def _load_json_arg(value):
    if isinstance(value, str):
        return json.loads(value)
    return value


def _assert_customer_write_allowed(pos_profile_doc=None, company=None):
    return assert_pos_profile_write_allowed(pos_profile_doc, company=company)


def _mobile_search_keys(value):
    digits = "".join(character for character in cstr(value or "") if character.isdigit())
    if not digits:
        return []
    keys = {digits}
    if digits.startswith("00") and len(digits) > 2:
        keys.add(digits[2:])
    if digits.startswith("0") and len(digits) > 1:
        keys.add(digits[1:])
    for tail_length in (10, 9, 8):
        if len(digits) > tail_length:
            keys.add(digits[-tail_length:])
    return [key for key in keys if len(key) >= 4]


def _mobile_matches_search(mobile_no, search_term):
    customer_keys = _mobile_search_keys(mobile_no)
    search_keys = _mobile_search_keys(search_term)
    return any(
        search_key in customer_key or customer_key in search_key
        for search_key in search_keys
        for customer_key in customer_keys
    )


def _normalize_tax_id(value):
    return "".join(
        character.lower()
        for character in cstr(value or "")
        if character.isalnum()
    )


def _customer_matches_search(customer, search_term):
    normalized_term = cstr(search_term or "").strip().lower()
    if not normalized_term:
        return True

    search_parts = [part for part in normalized_term.split() if part]
    search_text = "\n".join(
        cstr(value or "").lower()
        for value in (
            customer.get("customer_name"),
            customer.get("name"),
            customer.get("mobile_no"),
            customer.get("email_id"),
            customer.get("tax_id"),
            "".join(
                character
                for character in cstr(customer.get("mobile_no") or "")
                if character.isdigit()
            ),
            _normalize_tax_id(customer.get("tax_id")),
        )
    )
    text_match = all(part in search_text for part in search_parts)
    return text_match or _mobile_matches_search(customer.get("mobile_no"), search_term)


def _find_duplicate_customer_records(
    customer_name=None,
    mobile_no=None,
    email_id=None,
    tax_id=None,
    exclude_customer=None,
    allow_duplicate_names=False,
):
    """Return exact duplicate candidates without loading the full customer table."""
    checks = []
    if customer_name and not allow_duplicate_names:
        checks.append(("customer_name", str(customer_name).strip()))
    if mobile_no:
        checks.append(("mobile_no", str(mobile_no).strip()))
    if email_id:
        checks.append(("email_id", str(email_id).strip().lower()))
    if tax_id:
        checks.append(("tax_id", str(tax_id).strip()))

    matches = {}
    for fieldname, value in checks:
        if not value:
            continue
        filters = {fieldname: value, "disabled": 0}
        if exclude_customer:
            filters["name"] = ["!=", exclude_customer]
        for customer in frappe.get_all(
            "Customer",
            filters=filters,
            fields=["name", "customer_name", "mobile_no", "email_id", "tax_id"],
            limit_page_length=5,
        ):
            customer_name_key = customer.get("name")
            if not customer_name_key:
                continue
            match = matches.setdefault(customer_name_key, dict(customer, matching_fields=[]))
            match["matching_fields"].append(fieldname)

    return list(matches.values())


@frappe.whitelist()
def find_duplicate_customers(
    customer_name,
    company,
    pos_profile_doc,
    mobile_no=None,
    email_id=None,
    tax_id=None,
    customer_id=None,
):
    pos_profile_doc_obj = _assert_customer_write_allowed(pos_profile_doc, company=company)
    pos_profile = pos_profile_doc_obj.as_dict() if pos_profile_doc_obj else {}
    return _find_duplicate_customer_records(
        customer_name=customer_name,
        mobile_no=mobile_no,
        email_id=email_id,
        tax_id=tax_id,
        exclude_customer=customer_id,
        allow_duplicate_names=bool(pos_profile.get("posa_allow_duplicate_customer_names")),
    )


def get_customer_groups(pos_profile):
    customer_groups = []
    if pos_profile.get("customer_groups"):
        # Get items based on the item groups defined in the POS profile
        for data in pos_profile.get("customer_groups"):
            group_name = data.get("customer_group") if data else None
            if not group_name:
                continue
            customer_groups.extend([d.get("name") for d in get_child_nodes("Customer Group", group_name)])

    return list(set(customer_groups))


def get_child_nodes(group_type, root):
    if not root:
        return []
    result = frappe.db.get_value(group_type, root, ["lft", "rgt"])
    if not result:
        return []
    lft, rgt = result
    return frappe.get_all(
        group_type,
        filters={"lft": [">=", lft], "rgt": ["<=", rgt]},
        fields=["name", "lft", "rgt"],
        order_by="lft",
    )


def get_customer_group_condition(pos_profile):
    cond = "disabled = 0"
    customer_groups = get_customer_groups(pos_profile)
    if customer_groups:
        escaped_groups = [frappe.db.escape(g) for g in customer_groups]
        cond = " customer_group in ({})".format(", ".join(escaped_groups))

    return cond


@frappe.whitelist()
def get_customer_credit_summary(customer, pos_profile, company=None):
    """Show an on-demand, company-scoped summary without mixing currencies."""
    from frappe.permissions import get_user_permissions
    from .pos_access import get_authorized_pos_profile, require_pos_profile_feature

    profile = get_authorized_pos_profile(pos_profile, company=company)
    require_pos_profile_feature(profile, "posa_show_customer_balance", _("Customer balance"))
    company = profile.company
    customer_doc = frappe.get_doc("Customer", customer)
    customer_doc.check_permission("read")
    groups = get_customer_groups(profile)
    if customer_doc.disabled or (groups and customer_doc.customer_group not in groups):
        frappe.throw(_("Customer is not available in this POS Profile."), frappe.PermissionError)

    invoice_filters = {
        "customer": customer_doc.name,
        "company": company,
        "docstatus": 1,
        "outstanding_amount": (">", 0),
    }

    def totals(filters):
        rows = frappe.get_list(
            "Sales Invoice",
            filters=filters,
            fields=["party_account_currency", {"SUM": "outstanding_amount", "as": "amount"}],
            group_by="party_account_currency",
            order_by="party_account_currency",
            limit_page_length=0,
        )
        return {row.party_account_currency: flt(row.amount) for row in rows if row.party_account_currency}

    date = nowdate()
    outstanding = overdue = None
    if frappe.has_permission("Sales Invoice", "read", ignore_share_permissions=True):
        invoice_filters["posting_date"] = ("<=", date)
        outstanding = totals(invoice_filters)
        overdue = totals({**invoice_filters, "due_date": ("<", date)})

    last_payment = None
    if frappe.has_permission("Payment Entry", "read", ignore_share_permissions=True):
        payments = frappe.get_list(
            "Payment Entry",
            filters={
                "company": company,
                "party_type": "Customer",
                "party": customer_doc.name,
                "payment_type": "Receive",
                "docstatus": 1,
                "posting_date": ("<=", date),
            },
            fields=["posting_date", "paid_amount", "paid_from_account_currency"],
            order_by="posting_date desc, creation desc, name desc",
            limit_page_length=1,
        )
        if payments:
            payment = payments[0]
            last_payment = {
                "date": cstr(payment.posting_date),
                "amount": flt(payment.paid_amount),
                "currency": payment.paid_from_account_currency,
            }

    currency = frappe.get_cached_value("Company", company, "default_currency")
    available_credit = None
    # ERPNext credit exposure includes orders and ledger activity outside invoice lists.
    # Restrict this company-wide aggregate to users with unrestricted accounts access.
    user = frappe.session.user
    restricted = set(get_user_permissions(user)) - {"Company", "Customer"}
    can_read_exposure = (
        "Accounts Manager" in frappe.get_roles(user)
        and not restricted
        and all(
            frappe.has_permission(doctype, "read", ignore_share_permissions=True)
            for doctype in ("GL Entry", "Sales Order", "Delivery Note")
        )
    )
    if user == "Administrator" or can_read_exposure:
        from erpnext.selling.doctype.customer import customer as customer_api

        settings = getattr(customer_api, "get_credit_limit_settings", None)
        if callable(settings):
            limit, bypass = settings(customer_doc.name, company)
        else:
            # Earlier v16 releases expose the limit alone and include open orders
            # when checking the customer's exposure.
            limit = customer_api.get_credit_limit(customer_doc.name, company)
            bypass = False
        if limit > 0:
            exposure = customer_api.get_customer_outstanding(
                customer_doc.name, company, ignore_outstanding_sales_order=bypass
            )
            available_credit = max(0, flt(limit - exposure))

    return {
        "company": company,
        "currency": currency,
        "as_of": date,
        "outstanding": outstanding,
        "overdue": overdue,
        "available_credit": available_credit,
        "last_payment": last_payment,
    }


@frappe.whitelist()
def get_customer_balance(customer, company=None):
    if not customer:
        return {"balance": None, "customer_name": None, "currency": None}

    if not company:
        if frappe.db.exists("DocType", "POS Session"):
            pos_session = frappe.db.get_value(
                "POS Session",
                {"user": frappe.session.user, "status": "Open"},
                "pos_profile",
            )
            if pos_session:
                company = frappe.db.get_value("POS Profile", pos_session, "company")
        if not company:
            company = frappe.defaults.get_user_default("Company") or frappe.db.get_default("Company")

    from erpnext.accounts.party import get_dashboard_info

    try:
        customer_name = frappe.db.get_value("Customer", customer, "customer_name")

        dashboard_info = get_dashboard_info("Customer", customer)
        company_data = [d for d in (dashboard_info or []) if d.get("company") == company]

        if company_data and company_data[0].get("total_unpaid") is not None:
            balance = flt(company_data[0]["total_unpaid"])
        else:
            balance = None

        return {
            "balance": balance,
            "customer_name": customer_name if dashboard_info is not None else None,
            "currency": company_data[0].get("currency") if company_data else None,
        }
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), _("Error fetching customer balance"))
        return {"balance": None, "customer_name": None, "currency": None}


@frappe.whitelist()
def get_customer_names(pos_profile, limit=None, offset=None, start_after=None, modified_after=None):
    _pos_profile = json.loads(pos_profile)
    ttl = _pos_profile.get("posa_server_cache_duration")
    if ttl:
        ttl = int(ttl) * 60

    @redis_cache(ttl=ttl or 1800)
    def __get_customer_names(pos_profile, limit=None, offset=None, start_after=None, modified_after=None):
        return _get_customer_names(pos_profile, limit, offset, start_after, modified_after)

    def _get_customer_names(pos_profile, limit=None, offset=None, start_after=None, modified_after=None):
        pos_profile = json.loads(pos_profile)
        filters = {"disabled": 0}

        customer_groups = get_customer_groups(pos_profile)
        if customer_groups:
            filters["customer_group"] = ["in", customer_groups]

        if modified_after:
            try:
                parsed_modified_after = get_datetime(modified_after)
            except Exception:
                frappe.throw(_("modified_after must be a valid ISO datetime"))
            filters["modified"] = [">", parsed_modified_after.isoformat()]

        if start_after:
            filters["name"] = [">", start_after]

        customers = frappe.get_all(
            "Customer",
            filters=filters,
            fields=[
                "name",
                "modified",
                "mobile_no",
                "email_id",
                "tax_id",
                "customer_name",
                "loyalty_program",
                "default_price_list",
                "customer_group",
                "territory",
                "primary_address",
            ],
            order_by="name",
            limit_start=None if start_after else offset,
            limit_page_length=limit,
        )
        return customers

    if _pos_profile.get("posa_use_server_cache") and not (limit or offset or start_after or modified_after):
        return __get_customer_names(pos_profile, limit, offset, start_after, modified_after)
    else:
        return _get_customer_names(pos_profile, limit, offset, start_after, modified_after)


@frappe.whitelist()
def search_customers(pos_profile, search_term, limit=200):
    """Search profile-eligible customers across their POS-facing identifiers."""
    profile = _load_json_arg(pos_profile) or {}
    search_term = cstr(search_term or "").strip()
    if not search_term:
        return []

    try:
        result_limit = max(1, min(int(limit or 200), 200))
    except (TypeError, ValueError):
        result_limit = 200

    search_keys = _mobile_search_keys(search_term)
    mobile_fragment = max(search_keys, key=len)[-4:] if search_keys else search_term
    normalized_tax_id = _normalize_tax_id(search_term)
    tax_fragment = normalized_tax_id[-4:] if normalized_tax_id else search_term
    filters = {"disabled": 0}
    customer_groups = get_customer_groups(profile)
    if customer_groups:
        filters["customer_group"] = ["in", customer_groups]

    or_filters = [
        ["name", "like", f"%{search_term}%"],
        ["customer_name", "like", f"%{search_term}%"],
        ["email_id", "like", f"%{search_term}%"],
        ["mobile_no", "like", f"%{mobile_fragment}%"],
        ["tax_id", "like", f"%{tax_fragment}%"],
    ]

    candidates = frappe.get_all(
        "Customer",
        filters=filters,
        or_filters=or_filters,
        fields=[
            "name",
            "modified",
            "mobile_no",
            "email_id",
            "tax_id",
            "customer_name",
            "loyalty_program",
            "default_price_list",
            "customer_group",
            "territory",
            "primary_address",
        ],
        order_by="name",
        limit_page_length=max(result_limit * 5, 500),
    )
    return [
        customer
        for customer in candidates
        if _customer_matches_search(customer, search_term)
    ][:result_limit]


@frappe.whitelist()
def get_customers_count(pos_profile):
    pos_profile = json.loads(pos_profile)
    filters = {"disabled": 0}
    customer_groups = get_customer_groups(pos_profile)
    if customer_groups:
        filters["customer_group"] = ["in", customer_groups]
    return frappe.db.count("Customer", filters)


@frappe.whitelist()
def get_customer_info(customer=None, company=None):
    customer = cstr(customer or "").strip()
    if not customer:
        return {}

    customer = frappe.get_doc("Customer", customer)

    res = {"loyalty_points": None, "conversion_factor": None}

    res["email_id"] = customer.email_id
    res["mobile_no"] = customer.mobile_no
    res["image"] = customer.image
    res["loyalty_program"] = customer.loyalty_program
    res["customer_price_list"] = customer.default_price_list
    res["customer_group"] = customer.customer_group
    res["customer_type"] = customer.customer_type
    res["territory"] = customer.territory
    res["birthday"] = customer.posa_birthday
    res["gender"] = customer.gender
    res["tax_id"] = customer.tax_id
    res["posa_discount"] = customer.posa_discount
    res["name"] = customer.name
    res["customer_name"] = customer.customer_name
    res["customer_group_price_list"] = frappe.get_value(
        "Customer Group", customer.customer_group, "default_price_list"
    )

    effective_price_list = res.get("customer_price_list") or res.get("customer_group_price_list")
    if effective_price_list:
        res["price_list_currency"] = frappe.get_value("Price List", effective_price_list, "currency")
    else:
        res["price_list_currency"] = None

    if customer.loyalty_program:
        lp_details = get_loyalty_program_details_with_points(
            customer.name,
            customer.loyalty_program,
            silent=True,
            include_expired_entry=False,
        )
        res["loyalty_points"] = lp_details.get("loyalty_points")
        res["conversion_factor"] = lp_details.get("conversion_factor")

    company = cstr(company or "").strip()
    if company:
        stored_value = get_stored_value_summary(customer=customer.name, company=company)
        res["stored_value_balance"] = stored_value.get("available_amount", 0)
        res["stored_value_sources"] = stored_value.get("source_count", 0)
    else:
        res["stored_value_balance"] = 0
        res["stored_value_sources"] = 0

    addresses = frappe.db.sql(
        """
	SELECT
	    address.name as address_name,
	    address.address_line1,
	    address.address_line2,
	    address.city,
	    address.state,
	    address.country,
	    address.address_type
	FROM `tabAddress` address
	INNER JOIN `tabDynamic Link` link
	    ON (address.name = link.parent)
	WHERE
	    link.link_doctype = 'Customer'
	    AND link.link_name = %s
	    AND address.disabled = 0
	    AND address.address_type = 'Shipping'
	ORDER BY address.creation DESC
	LIMIT 1
	""",
        (customer.name,),
        as_dict=True,
    )

    if addresses:
        addr = addresses[0]
        res["address_line1"] = addr.address_line1 or ""
        res["address_line2"] = addr.address_line2 or ""
        res["city"] = addr.city or ""
        res["state"] = addr.state or ""
        res["country"] = addr.country or ""

    return res


@frappe.whitelist()
def create_customer(
    customer_name,
    company,
    pos_profile_doc,
    customer_id=None,
    tax_id=None,
    mobile_no=None,
    email_id=None,
    referral_code=None,
    birthday=None,
    customer_group=None,
    territory=None,
    customer_type=None,
    gender=None,
    method="create",
    address_line1=None,
    city=None,
    country=None,
):
    pos_profile_doc_obj = _assert_customer_write_allowed(pos_profile_doc, company=company)
    pos_profile = pos_profile_doc_obj.as_dict() if pos_profile_doc_obj else {}

    # Format birthday to MySQL compatible format (YYYY-MM-DD) if provided
    formatted_birthday = None
    if birthday:
        try:
            # Try to parse date in DD-MM-YYYY format
            if "-" in birthday:
                date_parts = birthday.split("-")
                if len(date_parts) == 3:
                    day, month, year = date_parts
                    formatted_birthday = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
            # If format is already YYYY-MM-DD, use as is
            elif len(birthday) == 10 and birthday[4] == "-" and birthday[7] == "-":
                formatted_birthday = birthday
        except Exception:
            frappe.log_error(f"Error formatting birthday: {birthday}", "POS Awesome")

    if method == "create":
        duplicate_customers = _find_duplicate_customer_records(
            customer_name=customer_name,
            mobile_no=mobile_no,
            email_id=email_id,
            tax_id=tax_id,
            allow_duplicate_names=bool(pos_profile.get("posa_allow_duplicate_customer_names")),
        )
        if duplicate_customers:
            existing = duplicate_customers[0]
            frappe.throw(
                _("Customer already exists: {0}").format(
                    existing.get("customer_name") or existing.get("name")
                )
            )
        else:
            customer = frappe.get_doc(
                {
                    "doctype": "Customer",
                    "customer_name": customer_name,
                    "posa_referral_company": company,
                    "tax_id": tax_id,
                    "mobile_no": mobile_no,
                    "email_id": email_id,
                    "posa_referral_code": referral_code,
                    "posa_birthday": formatted_birthday,
                    "customer_type": customer_type,
                    "gender": gender,
                }
            )
            if customer_group:
                customer.customer_group = customer_group
            else:
                customer.customer_group = "All Customer Groups"
            if territory:
                customer.territory = territory
            else:
                customer.territory = "All Territories"

            customer.save()

            if address_line1 or city:
                args = {
                    "name": f"{customer.customer_name} - Shipping",
                    "doctype": "Customer",
                    "customer": customer.name,
                    "address_line1": address_line1 or "",
                    "address_line2": "",
                    "city": city or "",
                    "state": "",
                    "pincode": "",
                    "country": country or "",
                    "company": company,
                    "pos_profile_doc": pos_profile_doc,
                }
                make_address(json.dumps(args))

            return customer
    elif method == "update":
        customer_doc = frappe.get_doc("Customer", customer_id)
        customer_doc.customer_name = customer_name
        customer_doc.tax_id = tax_id
        customer_doc.mobile_no = mobile_no
        customer_doc.email_id = email_id
        customer_doc.posa_referral_code = referral_code
        customer_doc.posa_birthday = formatted_birthday
        customer_doc.customer_type = customer_type
        customer_doc.gender = gender
        customer_doc.save()

        # ensure contact details are synced correctly
        if mobile_no:
            set_customer_info(
                customer_doc.name,
                "mobile_no",
                mobile_no,
                pos_profile_doc=pos_profile_doc,
                company=company,
            )
        if email_id:
            set_customer_info(
                customer_doc.name,
                "email_id",
                email_id,
                pos_profile_doc=pos_profile_doc,
                company=company,
            )

        existing_address_name = frappe.db.get_value(
            "Dynamic Link",
            {
                "link_doctype": "Customer",
                "link_name": customer_id,
                "parenttype": "Address",
            },
            "parent",
        )

        if existing_address_name:
            address_doc = frappe.get_doc("Address", existing_address_name)
            address_doc.address_line1 = address_line1 or ""
            address_doc.city = city or ""
            address_doc.country = country or ""
            address_doc.save()
        else:
            if address_line1 or city:
                args = {
                    "name": f"{customer_doc.customer_name} - Shipping",
                    "doctype": "Customer",
                    "customer": customer_doc.name,
                    "address_line1": address_line1 or "",
                    "address_line2": "",
                    "city": city or "",
                    "state": "",
                    "pincode": "",
                    "country": country or "",
                    "company": company,
                    "pos_profile_doc": pos_profile_doc,
                }
                make_address(json.dumps(args))

        return customer_doc


@frappe.whitelist()
def set_customer_info(customer, fieldname, value="", pos_profile_doc=None, company=None):
    _assert_customer_write_allowed(pos_profile_doc, company=company)

    if fieldname == "loyalty_program":
        frappe.db.set_value("Customer", customer, "loyalty_program", value)

    contact = frappe.get_cached_value("Customer", customer, "customer_primary_contact") or ""

    if contact:
        contact_doc = frappe.get_doc("Contact", contact)
        if fieldname == "email_id":
            contact_doc.set("email_ids", [{"email_id": value, "is_primary": 1}])
            frappe.db.set_value("Customer", customer, "email_id", value)
        elif fieldname == "mobile_no":
            contact_doc.set("phone_nos", [{"phone": value, "is_primary_mobile_no": 1}])
            frappe.db.set_value("Customer", customer, "mobile_no", value)
        contact_doc.save()

    else:
        contact_doc = frappe.new_doc("Contact")
        contact_doc.first_name = customer
        contact_doc.is_primary_contact = 1
        contact_doc.is_billing_contact = 1
        if fieldname == "mobile_no":
            contact_doc.add_phone(value, is_primary_mobile_no=1, is_primary_phone=1)

        if fieldname == "email_id":
            contact_doc.add_email(value, is_primary=1)

        contact_doc.append("links", {"link_doctype": "Customer", "link_name": customer})

        contact_doc.flags.ignore_mandatory = True
        contact_doc.save()
        frappe.set_value("Customer", customer, "customer_primary_contact", contact_doc.name)


@frappe.whitelist()
def get_customer_addresses(customer):
    return frappe.db.sql(
        """
        SELECT
            address.name,
            address.address_line1,
            address.address_line2,
            address.address_title,
            address.city,
            address.state,
            address.country,
            address.address_type
        FROM `tabAddress` as address
        INNER JOIN `tabDynamic Link` AS link
                                ON address.name = link.parent
        WHERE link.link_doctype = 'Customer'
            AND link.link_name = %s
            AND address.disabled = 0
        ORDER BY address.name
        """,
        (customer,),
        as_dict=1,
    )


@frappe.whitelist()
def make_address(args):
    args = _load_json_arg(args)
    _assert_customer_write_allowed(args.get("pos_profile_doc"), company=args.get("company"))

    address = frappe.get_doc(
        {
            "doctype": "Address",
            "address_title": args.get("name"),
            "address_line1": args.get("address_line1"),
            "address_line2": args.get("address_line2"),
            "city": args.get("city"),
            "state": args.get("state"),
            "pincode": args.get("pincode"),
            "country": args.get("country"),
            "address_type": "Shipping",
            "links": [{"link_doctype": args.get("doctype"), "link_name": args.get("customer")}],
        }
    ).insert()

    return address


@frappe.whitelist()
def get_sales_person_names(pos_profile=None):
    return fetch_sales_person_names(pos_profile=pos_profile)
