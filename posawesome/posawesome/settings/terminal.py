"""Optional printer preferences for a verified mTLS client. Never grants POS access."""

import hashlib
import hmac
import json
from urllib.parse import unquote

import frappe
from frappe import _

DOCTYPE = "POS Awesome Terminal"
FIELDS = {"device__label": "terminal_label", "device__printer": "printer", "device__enabled": "enabled"}


def client_key(environ, proxy_secret=None):
    """Accept server-set TLS variables or an authenticated, configured TLS terminator."""
    if environ.get("SSL_CLIENT_VERIFY") == "SUCCESS":
        pem = environ.get("SSL_CLIENT_CERT")
    elif (
        isinstance(proxy_secret, str)
        and len(proxy_secret) >= 32
        and environ.get("HTTP_X_POSA_CLIENT_VERIFY") == "SUCCESS"
        and hmac.compare_digest(proxy_secret.encode(), environ.get("HTTP_X_POSA_PROXY_TOKEN", "").encode())
    ):
        pem = unquote(environ.get("HTTP_X_POSA_CLIENT_CERT", ""))
    else:
        return None
    if not pem or len(pem) > 16384:
        return None
    from cryptography import x509
    from cryptography.exceptions import UnsupportedAlgorithm
    from cryptography.hazmat.primitives import serialization

    try:
        cert = x509.load_pem_x509_certificate(pem.encode())
        key = cert.public_key().public_bytes(
            serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
        )
    except (ValueError, UnsupportedAlgorithm):
        return None
    return hashlib.sha256(key).hexdigest()


def binding_for(profile):
    request = getattr(frappe.local, "request", None)
    if not request:
        return None
    key = client_key(request.environ, frappe.conf.get("posa_terminal_proxy_token"))
    if not key:
        return None
    return hashlib.sha256(
        json.dumps([frappe.local.site, profile.company, profile.name, key]).encode()
    ).hexdigest()


def lookup(profile, binding):
    if not binding or not frappe.db.exists("DocType", DOCTYPE):
        return None
    return frappe.db.get_value(
        DOCTYPE,
        {"binding": binding, "company": profile.company, "pos_profile": profile.name},
        ["name", "modified", "terminal_label", "printer", "enabled"],
        as_dict=True,
    )


def terminal_context(profile):
    if frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
        return None
    binding = binding_for(profile)
    if not binding or not profile.has_permission("write") or not frappe.db.exists("DocType", DOCTYPE):
        return None
    row = lookup(profile, binding) or {}
    # Bind the review to this client even when two new devices have identical defaults.
    return {
        "reference": binding[:16],
        "modified": row.get("modified"),
        "label": row.get("terminal_label") or "",
        "printer": row.get("printer") or "",
        "enabled": int(row.get("enabled") or 0),
    }


def opening_printer(profile):
    row = lookup(profile, binding_for(profile))
    return row.printer if row and row.enabled and row.printer else None


def save_terminal(profile, context, changes):
    if not context or not isinstance(changes, dict) or not changes or changes.keys() - FIELDS.keys():
        frappe.throw(_("Choose editable settings for this verified terminal."))
    binding = binding_for(profile)
    if not binding or binding[:16] != context["reference"]:
        frappe.throw(_("Refresh settings on the terminal being registered."))
    saved = lookup(profile, binding)
    if saved:
        doc = frappe.get_doc(DOCTYPE, saved.name, for_update=True)
        if doc.modified != context["modified"] or doc.binding != binding:
            frappe.throw(_("Terminal settings changed. Refresh before saving."))
    else:
        doc = frappe.new_doc(DOCTYPE)
        doc.update({"binding": binding, "company": profile.company, "pos_profile": profile.name})
    for key, value in changes.items():
        if key == "device__enabled":
            if type(value) is not int or value not in (0, 1):
                frappe.throw(_("Invalid terminal status."))
        else:
            if (
                not isinstance(value, str)
                or len(value) > 140
                or any(not ch.isprintable() or ch in "<>" for ch in value)
            ):
                frappe.throw(_("Invalid terminal or printer name."))
            value = value.strip()
        doc.set(FIELDS[key], value)
    if not doc.terminal_label:
        frappe.throw(_("Enter a name for this terminal."))
    doc.flags.from_settings_center = True
    doc.save(ignore_permissions=True)


def extend_bootinfo(bootinfo):
    """Hint only. Recheck the certificate, profile and registration on print."""
    request = getattr(frappe.local, "request", None)
    bootinfo.pop("posa_terminal_printing", None)
    if request and client_key(request.environ, frappe.conf.get("posa_terminal_proxy_token")):
        bootinfo["posa_terminal_printing"] = True
