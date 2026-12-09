import frappe

# The currency fields of the sales forms (CHW-109) were first hidden by Property Setters and shown for
# another currency by a « Devise étrangère » Client Script per form. ERPNext's own show and hide, and a
# visibility condition on the currency (in the fixtures), replaced both. A fixture removed from the app
# stays on the site, so they go here, once. The lists are those of the first version, kept as they were.
SALES_DOCTYPES = ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice")
CURRENCY_FIELDS = ("currency", "conversion_rate", "price_list_currency", "plc_conversion_rate")


def execute():
	for doctype in SALES_DOCTYPES:
		for fieldname in CURRENCY_FIELDS:
			frappe.delete_doc_if_exists("Property Setter", f"{doctype}-{fieldname}-hidden", force=True)
		frappe.delete_doc_if_exists("Client Script", f"{doctype} - Devise étrangère", force=True)
		frappe.clear_cache(doctype=doctype)
