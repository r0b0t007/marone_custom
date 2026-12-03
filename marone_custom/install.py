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


# Role matrix v3 (CHW-110): the Direction lets an order or invoice through past a customer's credit
# limit. Set only when empty, so a later choice made in Accounts Settings is kept.
CREDIT_CONTROLLER_ROLE = "Direction"

# Cheques received go to their own account until they are cashed, not to cash (CHW-110). Created by
# code, not fixtures, for the same reason as the expense types: an account belongs to a company, and
# a fixture would fail on a site whose company is not set up yet (prod before its setup wizard).
# Number of the generic chart; the CGNC chart (CHW-101) will map it to 5111.
CHEQUE_MODE_OF_PAYMENT = "Cheque"
CHEQUE_ACCOUNT_NAME = "Chèques à encaisser"
CHEQUE_ACCOUNT_NUMBER = "1120"


def after_install() -> None:
	"""Set the tenant site language (French first), the expense types and the document numbering."""
	from marone_custom.numbering import setup_document_numbering

	frappe.db.set_single_value("System Settings", "language", TENANT_LANGUAGE)
	setup_expense_claim_types()
	setup_document_numbering()
	setup_payment_approvals()


def setup_payment_approvals() -> None:
	"""Credit-limit role and cheque account. Runs at install, through a patch, and when a company is saved."""
	if not frappe.db.get_single_value("Accounts Settings", "credit_controller"):
		frappe.db.set_single_value("Accounts Settings", "credit_controller", CREDIT_CONTROLLER_ROLE)
	for company in frappe.get_all("Company", pluck="name"):
		setup_cheque_account(company)


def setup_cheque_account(company: str) -> str | None:
	"""The cheque account of the company, created next to its cash account, and set on the "Cheque"
	mode of payment if that company has no account there yet. Returns the account, or None when the
	company has no cash account yet (its chart is created later)."""
	account = frappe.db.get_value(
		"Account", {"company": company, "account_name": CHEQUE_ACCOUNT_NAME, "is_group": 0}
	)
	if not account:
		cash = frappe.db.get_value("Company", company, "default_cash_account")
		parent = cash and frappe.db.get_value("Account", cash, "parent_account")
		if not parent:
			return None
		number_taken = frappe.db.exists(
			"Account", {"company": company, "account_number": CHEQUE_ACCOUNT_NUMBER}
		)
		account = (
			frappe.get_doc(
				{
					"doctype": "Account",
					"account_name": CHEQUE_ACCOUNT_NAME,
					"account_number": None if number_taken else CHEQUE_ACCOUNT_NUMBER,
					"parent_account": parent,
					"company": company,
					"account_type": "Bank",
					"account_currency": frappe.get_cached_value("Company", company, "default_currency"),
				}
			)
			.insert(ignore_permissions=True)
			.name
		)
	if frappe.db.exists("Mode of Payment", CHEQUE_MODE_OF_PAYMENT):
		mode = frappe.get_doc("Mode of Payment", CHEQUE_MODE_OF_PAYMENT)
		if not any(row.company == company for row in mode.accounts):
			mode.append("accounts", {"company": company, "default_account": account})
			mode.save(ignore_permissions=True)
	return account


def company_saved(doc, method=None) -> None:
	"""Company on_update: once ERPNext has created its chart, give it the cheque account."""
	setup_cheque_account(doc.name)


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
