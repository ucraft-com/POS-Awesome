import frappe
from frappe import _
from frappe.model.document import Document


class POSAwesomeTerminal(Document):
    def validate(self):
        if not self.flags.from_settings_center:
            frappe.throw(_("Register this terminal from Settings Center."))
