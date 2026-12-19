"""Customer number resolution and optional WhatsApp Business receipt delivery."""

import hashlib
import re

import frappe
import phonenumbers
import requests
from frappe import _
from frappe.utils import cstr

from .customers import get_customer_groups
from .pos_access import get_authorized_pos_profile
from .terminal_state import get_active_terminal_cashier


def _phone(value, region):
    raw = re.sub(r"[\s().-]", "", cstr(value))
    if not re.fullmatch(r"\+?[0-9]{7,17}", raw):
        return ""
    if raw.startswith("00"):
        raw = "+" + raw[2:]
    try:
        number = phonenumbers.parse(raw, region or None)
    except phonenumbers.NumberParseException:
        return ""
    if not phonenumbers.is_valid_number(number):
        return ""
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)


def _receipt(doctype, name, profile_name):
    if doctype not in ("Sales Invoice", "POS Invoice") or not isinstance(name, str) or not name:
        frappe.throw(_("Select a submitted POS invoice."))
    invoice = frappe.get_doc(doctype, name)
    invoice.check_permission("read")
    if invoice.docstatus != 1 or not profile_name or invoice.pos_profile != profile_name:
        frappe.throw(_("This invoice cannot be shared from this register."), frappe.PermissionError)
    profile = get_authorized_pos_profile(profile_name, company=invoice.company)
    get_active_terminal_cashier(profile.name)
    return invoice, profile


def _recipient(invoice, profile, alternate=None):
    country = frappe.get_cached_value("Company", invoice.company, "country")
    region = cstr(frappe.get_cached_value("Country", country, "code") if country else "").upper()
    customer = frappe.get_doc("Customer", invoice.customer)
    customer.check_permission("read")
    groups = get_customer_groups(profile)
    if customer.disabled or (groups and customer.customer_group not in groups):
        frappe.throw(_("Customer is not available in this POS Profile."), frappe.PermissionError)
    if alternate is not None:
        return _phone(alternate, region), "alternate"
    if cstr(customer.mobile_no).strip():
        return _phone(customer.mobile_no, region), "customer"
    return _phone(invoice.get("contact_mobile"), region), "invoice"


def _config(company):
    settings = (frappe.conf.get("posa_whatsapp") or {}).get(company) or {}
    if (
        re.fullmatch(r"[0-9]+", cstr(settings.get("phone_number_id")))
        and settings.get("token")
        and settings.get("template")
        and settings.get("language")
    ):
        return settings
    return None


@frappe.whitelist()
def receipt_options(doctype: str, name: str, pos_profile: str, alternate: str | None = None):
    invoice, profile = _receipt(doctype, name, pos_profile)
    phone, source = _recipient(invoice, profile, alternate)
    return {"phone": phone, "source": source, "direct": bool(_config(invoice.company))}


def _post(settings, endpoint, **kwargs):
    url = f"https://graph.facebook.com/v23.0/{settings['phone_number_id']}/{endpoint}"
    try:
        response = requests.post(
            url,
            headers={"Authorization": "Bearer " + settings["token"]},
            timeout=(5, 20),
            allow_redirects=False,
            **kwargs,
        )
        if response.status_code == 200:
            return response.json()
    except (requests.RequestException, ValueError):
        pass
    frappe.throw(_("WhatsApp did not confirm the request. Check delivery before retrying."))


def _deliver(settings, invoice, profile, phone):
    letterhead = profile.get("letter_head") or None
    pdf = frappe.get_print(
        invoice.doctype,
        invoice.name,
        profile.get("print_format_for_online") or profile.get("print_format") or "Standard",
        doc=invoice,
        as_pdf=True,
        no_letterhead=int(not letterhead),
        letterhead=letterhead,
    )
    if not pdf or not pdf.startswith(b"%PDF-"):
        frappe.throw(_("Could not generate the receipt PDF."))
    filename = re.sub(r"[^\w.-]", "_", invoice.name) + ".pdf"
    media = _post(
        settings,
        "media",
        data={"messaging_product": "whatsapp", "type": "application/pdf"},
        files={"file": (filename, pdf, "application/pdf")},
    )
    if not media.get("id"):
        frappe.throw(_("WhatsApp did not accept the receipt PDF."))
    document = {"id": media["id"], "filename": filename}
    result = _post(
        settings,
        "messages",
        json={
            "messaging_product": "whatsapp",
            "to": phone[1:],
            "type": "template",
            "template": {
                "name": settings["template"],
                "language": {"code": settings["language"]},
                "components": [
                    {"type": "header", "parameters": [{"type": "document", "document": document}]}
                ],
            },
        },
    )
    if not result.get("messages") or not result["messages"][0].get("id"):
        frappe.throw(_("WhatsApp did not confirm the request. Check delivery before retrying."))
    return {"accepted": True}


@frappe.whitelist(methods=["POST"])
def send_receipt(doctype: str, name: str, pos_profile: str, phone: str, source: str):
    invoice, profile = _receipt(doctype, name, pos_profile)
    settings = _config(invoice.company)
    if not settings:
        frappe.throw(_("WhatsApp Business is not configured for this company."))
    verified, origin = _recipient(invoice, profile, phone if source == "alternate" else None)
    if not verified or verified != phone or origin != source:
        frappe.throw(_("The recipient changed. Reopen the invoice and verify the number."))
    # Guard against double clicks and uncertain provider responses across tabs.
    digest = hashlib.sha256(f"{doctype}|{name}|{phone}".encode()).hexdigest()
    key = frappe.cache.make_key(f"posa:whatsapp:{digest}")
    if not frappe.cache.set(key, "1", nx=True, ex=90):
        frappe.throw(_("This receipt was requested recently. Check WhatsApp before retrying."))
    return _deliver(settings, invoice, profile, phone)
