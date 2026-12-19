import unittest
from unittest.mock import MagicMock, patch

import frappe

from posawesome.posawesome.api import whatsapp as wa


class TestWhatsApp(unittest.TestCase):
    def setUp(self):
        self.invoice = frappe._dict(
            name="INV/1",
            doctype="Sales Invoice",
            company="Shop",
            customer="Customer",
            contact_mobile="+12025550134",
            pos_profile="Counter",
            docstatus=1,
        )
        self.profile = frappe._dict(name="Counter", print_format="Receipt", letter_head="Store")
        self.config = dict(phone_number_id="123", template="receipt", language="en_US", token="test")

    def test_recipient_priority_and_no_silent_substitution(self):
        customer = MagicMock(disabled=False, mobile_no="0300 1234567")
        with (
            patch.object(
                wa.frappe,
                "get_cached_value",
                side_effect=lambda dt, *_: "Pakistan" if dt == "Company" else "pk",
            ),
            patch.object(wa.frappe, "get_doc", return_value=customer),
        ):
            recipient = wa._recipient
            self.assertEqual(recipient(self.invoice, self.profile), ("+923001234567", "customer"))
            self.assertEqual(
                recipient(self.invoice, self.profile, "+12025550135"), ("+12025550135", "alternate")
            )
            self.assertEqual(recipient(self.invoice, self.profile, "123"), ("", "alternate"))
            self.assertEqual(customer.mobile_no, "0300 1234567")
            customer.mobile_no = "bad"
            self.assertEqual(recipient(self.invoice, self.profile), ("", "customer"))
            customer.mobile_no = ""
            self.assertEqual(recipient(self.invoice, self.profile), ("+12025550134", "invoice"))

    def test_requires_submitted_invoice_and_unlocked_authorized_profile(self):
        doc = MagicMock(docstatus=1, pos_profile="Counter", company="Shop")
        with (
            patch.object(wa.frappe, "get_doc", return_value=doc),
            patch.object(wa, "get_authorized_pos_profile", return_value=self.profile) as profile,
            patch.object(wa, "get_active_terminal_cashier", side_effect=PermissionError) as cashier,
            patch.object(wa.frappe, "throw", side_effect=PermissionError),
            patch.object(wa, "_", side_effect=str),
        ):
            for status, scope in [(0, "Counter"), (2, "Counter"), (1, "Other"), (1, "Counter")]:
                doc.docstatus = status
                with self.assertRaises(PermissionError):
                    wa._receipt("Sales Invoice", "INV/1", scope)
            cashier.assert_called_once_with("Counter")
            profile.assert_called_once_with("Counter", company="Shop")

    def test_changed_number_and_duplicate_click_do_not_send(self):
        with (
            patch.object(wa, "_receipt", return_value=(self.invoice, self.profile)),
            patch.object(wa, "_config", return_value=self.config),
            patch.object(wa, "_recipient", return_value=("+12025550134", "customer")),
            patch.object(wa.frappe, "cache", MagicMock()) as cache,
            patch.object(wa.frappe, "throw", side_effect=ValueError),
            patch.object(wa, "_", side_effect=str),
            patch.object(wa, "_deliver") as deliver,
        ):
            cache.set.side_effect = [True, False]
            for phone in ["+12025550135", "+12025550134", "+12025550134"]:
                try:
                    wa.send_receipt("Sales Invoice", "INV/1", "Counter", phone, "customer")
                except ValueError:
                    continue
            deliver.assert_called_once_with(self.config, self.invoice, self.profile, "+12025550134")
            self.assertEqual(cache.set.call_count, 2)
            self.assertTrue(cache.set.call_args.kwargs["nx"])

    def test_sends_only_the_generated_document_to_the_confirmed_number(self):
        with (
            patch.object(wa.frappe, "get_print", return_value=b"%PDF-1.4") as render,
            patch.object(
                wa, "_post", side_effect=[{"id": "file"}, {"messages": [{"id": "accepted"}]}]
            ) as post,
        ):
            self.assertEqual(
                wa._deliver(self.config, self.invoice, self.profile, "+12025550135"), {"accepted": True}
            )
            self.assertEqual(render.call_args.args, ("Sales Invoice", "INV/1", "Receipt"))
            self.assertEqual(render.call_args.kwargs["letterhead"], "Store")
            data = post.call_args.kwargs["json"]
            self.assertEqual(data["to"], "12025550135")
            self.assertEqual(data["template"]["components"][0]["parameters"][0]["document"]["id"], "file")

    def test_alternate_number_cannot_bypass_customer_scope(self):
        customer = MagicMock(disabled=False, customer_group="Other")
        with (
            patch.object(wa.frappe, "get_doc", return_value=customer),
            patch.object(wa.frappe, "get_cached_value", return_value="pk"),
            patch.object(wa, "get_customer_groups", return_value=["Retail"]),
            patch.object(wa.frappe, "throw", side_effect=PermissionError),
            patch.object(wa, "_", side_effect=str),
            self.assertRaises(PermissionError),
        ):
            wa._recipient(self.invoice, self.profile, "+12025550135")

    def test_provider_timeout_never_reports_success_or_retries(self):
        with (
            patch.object(wa.requests, "post", side_effect=wa.requests.Timeout) as post,
            patch.object(wa.frappe, "throw", side_effect=ValueError),
            patch.object(wa, "_", side_effect=str),
            self.assertRaises(ValueError),
        ):
            wa._post(self.config, "messages", json={})
        post.assert_called_once()
