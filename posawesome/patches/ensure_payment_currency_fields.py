"""Fresh installs skip historical patches. Fill only missing payment fields."""

from copy import deepcopy

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from posawesome.patches.add_payment_entry_multi_currency_fields import FIELDS
from posawesome.patches.add_per_payment_multi_currency_fields import FIELDS_BY_DOCTYPE


def execute():
    create_custom_fields(deepcopy({**FIELDS_BY_DOCTYPE, "Payment Entry": FIELDS}), update=False)
