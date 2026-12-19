# WhatsApp receipts

Open **Invoice Mgmt → History → List → View invoice details**. Check the displayed recipient and get permission before sharing. Sharing is available online for submitted Sales Invoices and POS Invoices in the current profile.

- **Customer mobile** comes from the linked Customer. If the field is blank, the invoice contact number is shown as **Invoice mobile**. An invalid saved number is never silently replaced. Local numbers use the company country. Use the international prefix for a different country.
- **Other number** changes the recipient for this receipt only. Select **Customer number** to switch back. Neither action updates the Customer or invoice.
- **Open WhatsApp** opens the chat with the invoice number, company, date, up to eight item lines and the submitted total. Check the chat and press Send. **Download PDF** is optional. Attach it manually if needed. The chat URL contains the phone number and receipt summary, which may appear in browser history.
- **Send WhatsApp PDF** appears when the company has a WhatsApp Business Cloud API configuration. One click uploads the official PDF and requests delivery to the displayed number. This action immediately contacts Meta. An accepted request does not confirm delivery. Check WhatsApp before retrying a timeout. Duplicate requests for the same invoice and number are blocked for 90 seconds.

## Optional direct delivery

Use a WhatsApp Business sender with a token authorized for messaging. In Meta, create an approved utility template with a **document header**, static body and no variables or dynamic buttons. Use the exact approved template name and language code.

A site administrator can merge the following example into the site's private `site_config.json`. Replace the example key with the exact ERPNext company name. All authorized cashiers in that company's profiles can use this sender, including for alternate numbers. Keep the token on the server and out of Git, screenshots and support logs.

```json
{
  "posa_whatsapp": {
    "Example Company": {
      "phone_number_id": "1234567890",
      "token": "REPLACE_WITH_SERVER_TOKEN",
      "template": "pos_invoice_receipt",
      "language": "en_US"
    }
  }
}
```

Restart Bench after updating the configuration. Verify the profile's online print format and letterhead using a test invoice and an opted-in test recipient before enabling production delivery. Remove the company's entry and restart to return to chat mode. The integration uses Graph API v23.0 and does not publish a receipt URL.
