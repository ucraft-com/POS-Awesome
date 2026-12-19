from __future__ import annotations

import json
import logging
import time
from functools import cache
from typing import Any

import frappe

# Reusable ORM filter to exclude template items
HAS_VARIANTS_EXCLUSION = {"has_variants": 0}


logger = logging.getLogger(__name__)


def _get_mapping_value(source: Any, key: str, default: Any = None) -> Any:
    """Read a field from either a Frappe document-like object or a dict."""

    if source is None:
        return default

    if isinstance(source, dict):
        return source.get(key, default)

    if hasattr(source, "get"):
        return source.get(key, default)

    return getattr(source, key, default)


def _is_guest_user(user: str | None) -> bool:
    """Return True when the request user cannot perform POS writes."""

    return not user or user == "Guest"


def _is_profile_company_allowed(profile_company: str | None, company: str | None) -> bool:
    """Return True when a requested company is compatible with a POS Profile."""

    if not company:
        return True

    return bool(profile_company) and profile_company == company


def _is_profile_action_enabled(pos_profile: Any, action_flag: str | None) -> bool:
    """Return True when the optional POS Profile feature flag permits the action."""

    if not action_flag:
        return True

    return bool(_get_mapping_value(pos_profile, action_flag))


def _get_pos_profile_doc(pos_profile: Any):
    """Resolve a POS Profile name, dict, JSON string, or document-like object."""

    if pos_profile is None:
        return None

    if isinstance(pos_profile, str):
        raw_value = pos_profile.strip()
        if not raw_value:
            return None

        try:
            decoded_value = json.loads(raw_value)
        except Exception:
            decoded_value = raw_value

        if isinstance(decoded_value, dict):
            profile_name = decoded_value.get("name")
            if profile_name:
                if not frappe.db.exists("POS Profile", profile_name):
                    return None
                return frappe.get_cached_doc("POS Profile", profile_name)
            return None

        if isinstance(decoded_value, str) and decoded_value:
            if not frappe.db.exists("POS Profile", decoded_value):
                return None
            return frappe.get_cached_doc("POS Profile", decoded_value)

        return None

    if isinstance(pos_profile, dict):
        profile_name = pos_profile.get("name")
        if profile_name:
            if not frappe.db.exists("POS Profile", profile_name):
                return None
            return frappe.get_cached_doc("POS Profile", profile_name)
        return None

    profile_name = _get_mapping_value(pos_profile, "name")
    if profile_name and frappe.db.exists("POS Profile", profile_name):
        return pos_profile

    return None


def assert_pos_profile_write_allowed(pos_profile, action_flag=None, company=None):
    """Validate the current request can perform a POS Profile-scoped write.

    This intentionally does not replace document permissions or remove existing
    ``ignore_permissions`` usage. It centralizes the lightweight POS checks that
    write APIs can call before performing POS-specific persistence.
    """

    from frappe import _

    user = getattr(frappe.session, "user", None)
    if _is_guest_user(user):
        frappe.throw(_("Guest users are not allowed to perform POS write actions."))

    profile_doc = _get_pos_profile_doc(pos_profile)
    if pos_profile and not profile_doc:
        frappe.throw(_("POS Profile {0} was not found.").format(pos_profile))

    if (company or action_flag) and not profile_doc:
        frappe.throw(_("POS Profile is required for this POS write action."))

    if profile_doc and company:
        profile_company = _get_mapping_value(profile_doc, "company")
        if not _is_profile_company_allowed(profile_company, company):
            frappe.throw(
                _("POS Profile {0} is not allowed to write for company {1}.").format(
                    _get_mapping_value(profile_doc, "name", pos_profile),
                    company,
                )
            )

    if profile_doc and action_flag and not _is_profile_action_enabled(profile_doc, action_flag):
        frappe.throw(
            _("POS Profile {0} does not allow this action: {1}.").format(
                _get_mapping_value(profile_doc, "name", pos_profile),
                action_flag,
            )
        )

    return profile_doc


def expand_item_groups(item_groups):
    """Expand any parent item groups to include their children.

    This function takes a list of item groups and expands any parent groups
    to include all their descendants, while keeping leaf groups as-is.
    """
    if not item_groups:
        return item_groups

    try:
        from erpnext.utilities.doctype.item_group.item_group import get_child_groups
    except Exception:
        get_child_groups = None

    expanded_groups = set()
    for group in item_groups:
        if not group:
            continue

        # Check if this is a parent group
        is_group = frappe.db.get_value("Item Group", group, "is_group")

        if is_group:
            # If it's a parent group, get all its children
            if get_child_groups:
                try:
                    descendants = get_child_groups(group) or []
                    expanded_groups.update(descendants)
                except Exception:
                    # Fallback to database method
                    descendants = frappe.db.get_descendants("Item Group", group) or []
                    expanded_groups.update(descendants)
            else:
                descendants = frappe.db.get_descendants("Item Group", group) or []
                expanded_groups.update(descendants)
        else:
            # If it's a leaf group, add it directly
            expanded_groups.add(group)

    return list(expanded_groups)


def _ensure_pos_profile(pos_profile):
    """Return a ``(profile_dict, profile_json)`` tuple for the given input.

    The POS profile parameter can arrive as a JSON string, a python ``dict``,
    a bare profile name or even ``None`` (when the frontend has not yet loaded
    the active profile). This helper normalises those inputs so downstream code
    can rely on a fully populated dictionary and a JSON serialised
    representation of the same profile. If no valid profile can be resolved a
    user-facing validation error is raised.
    """
    from frappe import _, as_json

    profile_dict = None
    profile_json = None

    if isinstance(pos_profile, dict):
        profile_dict = pos_profile
        profile_json = as_json(pos_profile)
    elif isinstance(pos_profile, str):
        raw_value = pos_profile.strip()
        if raw_value:
            try:
                decoded_value = json.loads(raw_value)
            except Exception:
                decoded_value = raw_value

            if isinstance(decoded_value, dict):
                profile_dict = decoded_value
                profile_json = raw_value
            elif isinstance(decoded_value, str):
                if decoded_value:
                    profile_doc = frappe.get_doc("POS Profile", decoded_value)
                    profile_dict = profile_doc.as_dict()
                else:
                    profile_dict = get_active_pos_profile()
            elif decoded_value is None:
                profile_dict = get_active_pos_profile()
        else:
            profile_dict = get_active_pos_profile()
    elif pos_profile is None:
        profile_dict = get_active_pos_profile()

    if profile_dict and not profile_json:
        profile_json = as_json(profile_dict)

    if not profile_dict or not profile_json:
        frappe.throw(_("POS profile data is missing or invalid."))

    return profile_dict, profile_json


@frappe.whitelist()
def get_active_pos_profile(user=None):
    """Return the active POS profile for the given user."""
    from posawesome.posawesome.api.pos_access import get_authenticated_pos_user, get_authorized_pos_profile
    from posawesome.posawesome.settings.runtime import checkout_profile

    current_user = get_authenticated_pos_user()
    if user and user != current_user:
        frappe.throw(frappe._("You can only access your own active POS profile."), frappe.PermissionError)
    user = current_user
    profile = frappe.db.get_value("POS Profile User", {"user": user}, "parent")
    if not profile:
        profile = frappe.db.get_single_value("POS Settings", "pos_profile")
    if not profile:
        return None
    active = checkout_profile(get_authorized_pos_profile(profile))
    active.apply_fieldlevel_read_permissions()
    return active.as_dict()


@frappe.whitelist()
def get_warehouses(company=None):
    """Return non-group, non-disabled warehouses optionally scoped by company."""
    filters = {"is_group": 0, "disabled": 0}
    if company:
        filters["company"] = company
    return frappe.get_all("Warehouse", filters=filters, fields=["name", "warehouse_name"])


@frappe.whitelist()
def get_default_warehouse(company=None):
    """Return the default warehouse for the given company."""
    company = company or frappe.defaults.get_default("company")
    if not company:
        return None
    warehouse = frappe.db.get_single_value("Stock Settings", "default_warehouse")
    return warehouse


def _resolve_pos_profile_input(pos_profile=None):
    """Return a POS profile dict from a name, JSON string, dict or fallback."""

    if isinstance(pos_profile, dict):
        return pos_profile

    if isinstance(pos_profile, str):
        raw_value = pos_profile.strip()
        if not raw_value:
            return None

        try:
            decoded_value = json.loads(raw_value)
        except Exception:
            decoded_value = raw_value

        if isinstance(decoded_value, dict):
            return decoded_value

        if isinstance(decoded_value, str) and decoded_value:
            return frappe.get_cached_doc("POS Profile", decoded_value).as_dict()

    return None


def fetch_sales_person_names(pos_profile=None):
    """Return the list of enabled sales persons allowed for the active POS profile."""

    logger.info("Fetching sales persons...")

    try:
        profile = _resolve_pos_profile_input(pos_profile) or get_active_pos_profile()
        allowed = []
        if profile:
            allowed = [
                d.get("sales_person") for d in profile.get("posa_sales_persons", []) if d.get("sales_person")
            ]

        filters = {"enabled": 1}
        if allowed:
            filters["name"] = ["in", allowed]
            sales_persons = frappe.get_all(
                "Sales Person",
                filters=filters,
                fields=["name", "sales_person_name"],
                limit_page_length=100000,
                order_by="sales_person_name asc, name asc",
            )
        else:
            sales_persons = frappe.get_list(
                "Sales Person",
                filters=filters,
                fields=["name", "sales_person_name"],
                limit_page_length=100000,
                order_by="sales_person_name asc, name asc",
            )

        logger.info(
            "Found %s sales persons: %s",
            len(sales_persons),
            json.dumps(sales_persons),
        )

        return sales_persons
    except Exception as exc:
        logger.exception("Error fetching sales persons")
        frappe.log_error(
            f"Error fetching sales persons: {exc}",
            "POS Sales Person Error",
        )
        return []


def is_perf_logging_enabled() -> bool:
    """Return True when lightweight POS performance logging is enabled."""

    return bool(frappe.conf.get("posa_perf_log_enabled"))


def log_perf_event(event: str, started_at: float, **context):
    """Emit a structured performance log line when enabled."""

    if not is_perf_logging_enabled():
        return

    elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
    context_parts = [f"{key}={context[key]}" for key in sorted(context.keys())]
    context_str = " ".join(context_parts)
    logger.info("[POSA_PERF] event=%s elapsed_ms=%s %s", event, elapsed_ms, context_str)


@cache
def get_item_groups(pos_profile: str) -> list[str]:
    """Return all item groups for a POS profile, including descendants.

    The linked groups from the ``POS Item Group`` child table are
    expanded to include all of their descendants. Results are cached
    to avoid duplicate database calls within a process.


    """
    if not pos_profile or not frappe.db.exists("DocType", "POS Item Group"):
        return []

    groups = frappe.get_all(
        "POS Item Group",
        filters={"parent": pos_profile},
        pluck="item_group",
    )

    return expand_item_groups(groups)
