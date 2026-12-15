"""The signed-in user's preferences. Never accept a target user from the client."""

import frappe
from frappe import _

from posawesome.posawesome.api.utilities import get_available_languages

THEMES = ("Light", "Dark", "Automatic")


def account_preferences():
    user = frappe.session.user
    language, theme = frappe.db.get_value("User", user, ["language", "desk_theme"])
    return {
        "user": user,
        "language": language or "en",
        "theme": theme or "Automatic",
        "languages": [lang["code"] for lang in get_available_languages()],
    }


def save_account(preferences, changes):
    from frappe.core.doctype.user.user import switch_theme

    from posawesome.posawesome.api.utilities import apply_user_language

    if not isinstance(changes, dict) or not changes or changes.keys() - {"my__language", "my__theme"}:
        frappe.throw(_("Choose personal preferences only."))
    if "my__language" in changes and changes["my__language"] not in preferences["languages"]:
        frappe.throw(_("Choose an available language."))
    if "my__theme" in changes and changes["my__theme"] not in THEMES:
        frappe.throw(_("Choose an available theme."))
    if "my__theme" in changes:
        switch_theme(changes["my__theme"])
    if "my__language" in changes:
        apply_user_language(changes["my__language"])
