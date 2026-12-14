import frappe
from frappe import _
from frappe.model.document import Document


class POSAwesomeProfileSettings(Document):
    def validate(self):
        if not self.flags.from_profile_sync:
            frappe.throw(_("Change layout settings through the POS Profile or Settings Center."))
