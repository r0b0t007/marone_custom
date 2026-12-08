import frappe
from frappe import _

TENANT_LANGUAGE = "fr"

# Customer groups by trade (CHW-109). Created by code, not fixtures: they go under the site's root
# group, whose name ERPNext's setup wizard translates (and which a site without the wizard lacks), so
# a fixture naming the parent could not be imported everywhere. Groups only get a name here; price
# lists, payment terms and credit limits per group are set in the Desk if wanted.
CUSTOMER_GROUPS = (
	"Pâtisseries",
	"Boulangeries",
	"Hôtels",
	"Restaurants et cafés",
	"Traiteurs",
	"Revendeurs",
	"Cake designers",
	"Écoles et formations",
	"Particuliers",
)

# ERPNext's setup wizard creates these, in English. They are deleted when nothing uses them; a group
# still in use (a customer, a pricing rule...) stays until its records are moved to a French group.
ERPNEXT_DEFAULT_CUSTOMER_GROUPS = ("Individual", "Commercial", "Non Profit", "Government")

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
	"""Set the tenant site language (French first), the expense types, the document numbering and
	the customer groups."""
	from marone_custom.numbering import setup_document_numbering

	frappe.db.set_single_value("System Settings", "language", TENANT_LANGUAGE)
	setup_expense_claim_types()
	setup_document_numbering()
	setup_customer_groups()


def setup_customer_groups() -> None:
	"""Runs once: at install on a new site, and through a patch on a site installed before."""
	create_customer_groups()
	remove_unused_erpnext_customer_groups()


def create_customer_groups() -> None:
	"""A group that exists, renamed or moved by hand, is left as it is."""
	root = frappe.db.get_value(
		"Customer Group", {"is_group": 1, "parent_customer_group": ("is", "not set")}, "name"
	)
	if not root:
		root = (
			frappe.get_doc(
				{"doctype": "Customer Group", "customer_group_name": _("All Customer Groups"), "is_group": 1}
			)
			.insert(ignore_permissions=True)
			.name
		)
	for group in CUSTOMER_GROUPS:
		if frappe.db.exists("Customer Group", group):
			continue
		frappe.get_doc(
			{"doctype": "Customer Group", "customer_group_name": group, "parent_customer_group": root}
		).insert(ignore_permissions=True)


def remove_unused_erpnext_customer_groups() -> None:
	for group in ERPNEXT_DEFAULT_CUSTOMER_GROUPS:
		if not frappe.db.exists("Customer Group", group):
			continue
		if frappe.db.exists("Customer", {"customer_group": group}):
			continue
		# Other links (pricing rule, POS profile, settings...) are found by delete_doc: keep the group.
		frappe.db.savepoint("remove_customer_group")
		try:
			frappe.delete_doc("Customer Group", group, ignore_permissions=True)
		except frappe.LinkExistsError:
			frappe.db.rollback(save_point="remove_customer_group")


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
