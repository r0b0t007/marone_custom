import frappe
from morocco_localization.legal_identifiers import clean_ice, fill_invoice_identifiers

# The clients imported from the old system (CHW-109) got their ICE in ERPNext's tax number (tax_id),
# which is now hidden, and an empty ICE field, so invoices printed no ICE. A client without an ICE takes
# its tax number as ICE, spaces removed, and loses the tax number. A value that is not 15 digits moves
# too, so that it shows: saving that client asks for a valid ICE. Invoices not cancelled whose client
# ICE is empty then take it, as when morocco_localization added the field.


def execute():
	if not frappe.get_meta("Customer").has_field("ice"):
		return  # a new site, before morocco_localization's fields: no client yet
	for row in frappe.get_all(
		"Customer", filters={"tax_id": ["is", "set"]}, fields=["name", "tax_id", "ice"]
	):
		if (row.ice or "").strip():
			continue
		frappe.db.set_value(
			"Customer", row.name, {"ice": clean_ice(row.tax_id), "tax_id": None}, update_modified=False
		)
	fill_invoice_identifiers()
