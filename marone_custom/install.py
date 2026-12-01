import frappe

TENANT_LANGUAGE = "fr"

# Expense types for staff travel (CHW-379). Created by code, not fixtures: each type holds one
# expense account per company, and a fixture would carry those rows, fail on a site without that
# company, and overwrite the accounts the accountant set at the next sync. These records only get a
# name and a description. The account of each type is set per company by the accountant;
# morocco_localization refuses a claim while a type still points to the HRMS default account.
EXPENSE_CLAIM_TYPES = {
	"Carburant": "Gasoil ou essence pour un véhicule utilisé pour le travail.",
	"Péage": "Péage d'autoroute.",
	"Repas": "Repas pendant un déplacement.",
	"Hébergement": "Hôtel ou autre hébergement pendant un déplacement.",
	"Parking": "Parking et gardiennage.",
	"Transport": "Taxi, train, car ou avion.",
	"Divers": "Autre dépense de déplacement, à expliquer dans la note.",
}

# HRMS creates these at its own install (hrms.setup). They duplicate the French types (Food/Repas,
# Travel/Transport, Others/Divers), and "Medical" is a staff benefit, not a travel expense.
HRMS_DEFAULT_EXPENSE_CLAIM_TYPES = ("Calls", "Food", "Medical", "Others", "Travel")


def after_install() -> None:
	"""Set the tenant site language (French first), the expense types and the document numbering."""
	from marone_custom.numbering import setup_document_naming_rules

	frappe.db.set_single_value("System Settings", "language", TENANT_LANGUAGE)
	setup_expense_claim_types()
	setup_document_naming_rules()


def setup_expense_claim_types() -> None:
	"""Runs once: at install on a new site, and through a patch on a site installed before."""
	create_expense_claim_types()
	remove_unused_hrms_default_types()


def create_expense_claim_types() -> None:
	for expense_type, description in EXPENSE_CLAIM_TYPES.items():
		if frappe.db.exists("Expense Claim Type", expense_type):
			continue
		frappe.get_doc(
			{
				"doctype": "Expense Claim Type",
				"expense_type": expense_type,
				"description": description,
			}
		).insert(ignore_permissions=True)


def remove_unused_hrms_default_types() -> None:
	"""Delete the HRMS defaults that no claim uses. A type in use stays, so no claim loses its type."""
	for expense_type in HRMS_DEFAULT_EXPENSE_CLAIM_TYPES:
		if not frappe.db.exists("Expense Claim Type", expense_type):
			continue
		if frappe.db.exists("Expense Claim Detail", {"expense_type": expense_type}):
			continue
		frappe.delete_doc("Expense Claim Type", expense_type, ignore_permissions=True)
