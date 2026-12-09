import re

import frappe
from frappe import _
from morocco_localization.legal_identifiers import ICE_DIGITS, clean_ice, fill_invoice_identifiers

# The clients imported from the old system (CHW-109) got their ICE in ERPNext's tax number (tax_id),
# now hidden, and an empty ICE field, so invoices printed no ICE. For a client without an ICE:
# - a valid ICE (15 digits once spaces are removed) moves to the ICE field;
# - any other value goes to the client's notes, marked « ICE à corriger », so that it shows and is not
#   printed: invoices keep warning that the company has no ICE until it is corrected.
# The tax number is cleared and a comment on the client says what was done. Invoices not cancelled
# whose client ICE is empty then take it, as when morocco_localization added the field. A new site has
# no client: Frappe marks its patches done at install.


def execute():
	for row in frappe.get_all(
		"Customer",
		filters={"tax_id": ["is", "set"]},
		fields=["name", "tax_id", "ice", "customer_details"],
	):
		if (row.ice or "").strip():
			continue
		ice = clean_ice(row.tax_id)
		if re.fullmatch(rf"[0-9]{{{ICE_DIGITS}}}", ice):
			values = {"ice": ice, "tax_id": None}
			comment = _("ICE repris du numéro d'identification fiscal, où l'import l'avait placé.")
		else:
			note = _("ICE à corriger : {0}").format(row.tax_id.strip())
			values = {
				"tax_id": None,
				"customer_details": "\n".join(text for text in (row.customer_details, note) if text),
			}
			comment = _("Numéro d'identification fiscal déplacé dans les détails du client : ICE à corriger.")
		frappe.db.set_value("Customer", row.name, values, update_modified=False)
		frappe.get_doc(
			{
				"doctype": "Comment",
				"comment_type": "Info",
				"reference_doctype": "Customer",
				"reference_name": row.name,
				"content": comment,
			}
		).insert(ignore_permissions=True)
	fill_invoice_identifiers()
