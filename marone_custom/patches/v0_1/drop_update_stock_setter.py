import frappe


def execute():
	"""« Update stock » on invoices was hidden here by a Property Setter for one day (CHW-109); trade_import
	now hides it while a delivery note is required. The setter would keep it hidden if that switch were
	turned off, so it goes."""
	if frappe.db.exists("Property Setter", "Sales Invoice-update_stock-hidden"):
		frappe.delete_doc(
			"Property Setter", "Sales Invoice-update_stock-hidden", ignore_permissions=True, force=True
		)
		frappe.clear_cache(doctype="Sales Invoice")
