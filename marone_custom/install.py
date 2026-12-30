import frappe
from frappe import _
from frappe.model.rename_doc import rename_doc
from frappe.utils.nestedset import NestedSetChildExistsError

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

# ERPNext's setup wizard creates these, named in its own language: looked up in English and in the
# site's language. They are deleted when nothing uses them; a group still in use (a customer, a
# pricing rule...) stays until its records are moved to a French group.
ERPNEXT_DEFAULT_CUSTOMER_GROUPS = ("Individual", "Commercial", "Non Profit", "Government")

# ERPNext's default unit, « Nos » (numbers), prints as it is on quotes and invoices (« 1 Nos »): it is
# renamed « Unité » (CHW-109). The rename follows every link: articles, documents, conversion
# factors and the default unit in Stock Settings.
ERPNEXT_DEFAULT_UOM = "Nos"
TENANT_DEFAULT_UOM = "Unité"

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

# Sales TVA (CHW-395): every sale carries 20 %, no client is exempt (owner, 2026-12-30). trade_import
# applies each company's default sales tax template (fixtures/trade_import_settings.json); the other
# sales template ERPNext creates for Morocco (« Morroco VAT 10% », renamed « Morocco VAT 10% » by
# morocco_localization) is disabled, so nobody picks it. Disabled, not deleted: it can be enabled
# again. Documents that used it keep their rows: trade_import drops the link to a disabled template
# on their returns, amendments and the documents made from them. Item tax templates and purchase
# templates stay: both serve purchases. A company created after the setup wizard keeps both
# templates until disable_other_sales_tva() runs again (console).


def after_install() -> None:
	"""Set the tenant site language (French first), the expense types, the document numbering, no
	subscriptions and, on a site already set up, the customer groups and the « Unité » unit (a new
	site gets them after its setup wizard)."""
	from marone_custom.numbering import setup_document_numbering

	frappe.db.set_single_value("System Settings", "language", TENANT_LANGUAGE)
	setup_expense_claim_types()
	setup_document_numbering()
	if frappe.is_setup_complete():
		setup_customer_groups()
		rename_default_uom_or_log()
	turn_off_subscriptions()
	disable_other_sales_tva()


def after_setup_wizard(_wizard_args=None) -> None:
	# An error here would roll the whole wizard back, company and chart of accounts included: log it
	# instead. The groups can then be set up from the console with setup_customer_groups().
	frappe.db.savepoint("setup_customer_groups")
	try:
		setup_customer_groups()
	except Exception:
		frappe.db.rollback(save_point="setup_customer_groups")
		frappe.log_error("Groupes de clients non créés")
	# The wizard creates ERPNext's units and makes « Nos » the default.
	rename_default_uom_or_log()
	# and the company's tax templates
	frappe.db.savepoint("disable_other_sales_tva")
	try:
		disable_other_sales_tva()
	except Exception:
		frappe.db.rollback(save_point="disable_other_sales_tva")
		frappe.log_error("Modèles de TVA des ventes non désactivés")


def turn_off_subscriptions() -> None:
	"""The owner does not invoice by subscription (2026-12-19). ERPNext's switch (Accounts Settings,
	« Enable Subscription », on by default) hides the subscription section of sales and purchase
	invoices, POS invoices and payment requests with its own Property Setters, which a fixture would
	fight. Runs at install and once
	through a patch; switching it back on in Accounts Settings shows the section again."""
	from erpnext.accounts.doctype.accounts_settings.accounts_settings import toggle_subscription_sections

	frappe.db.set_single_value("Accounts Settings", "enable_subscription", 0)
	toggle_subscription_sections(hide=True)


def disable_other_sales_tva() -> None:
	"""Disable the sales tax templates that are not their company's default, in a company that has an
	enabled default. Runs at install, after the setup wizard (which creates the company and its
	templates) and once through a patch; a template enabled again by hand stays enabled."""
	template = "Sales Taxes and Charges Template"
	# a company without a default keeps its templates: it would be left with none, and trade_import
	# refuses its sales until one is ticked « Par défaut »: logged
	companies = frappe.get_all(template, filters={"is_default": 1, "disabled": 0}, pluck="company")
	without = [name for name in frappe.get_all("Company", pluck="name") if name not in companies]
	if without:
		frappe.log_error(
			"TVA des ventes : société sans modèle de taxes de vente par défaut",
			"Ces sociétés ne peuvent pas enregistrer de ventes tant qu'aucun modèle n'est coché « Par "
			"défaut » : " + ", ".join(without),
		)
	for name in frappe.get_all(
		template, filters={"company": ("in", companies), "is_default": 0, "disabled": 0}, pluck="name"
	):
		frappe.db.set_value(template, name, "disabled", 1)


def rename_default_uom_or_log() -> None:
	"""Runs after the setup wizard, at install on a site already set up, and once through a patch on a
	site installed before. A failure (an article listing both units, Stock Settings refusing its save)
	is logged and leaves « Nos » as it was: it never stops the wizard, an install or a migrate; the
	rename can be run again from the console once the cause is fixed."""
	frappe.db.savepoint("rename_default_uom")
	try:
		rename_default_uom()
	except Exception:
		frappe.db.rollback(save_point="rename_default_uom")
		frappe.log_error(_("Unité « {0} » non renommée").format(ERPNEXT_DEFAULT_UOM))


def rename_default_uom(old: str | None = None, new: str | None = None) -> None:
	"""When the new unit exists already (made by hand, in any case or accents), « Nos » is merged
	into it, which keeps « whole number » if « Nos » had it."""
	old, new = old or ERPNEXT_DEFAULT_UOM, new or TENANT_DEFAULT_UOM
	if not frappe.db.exists("UOM", old):
		return
	# The database compares names without case or accents: merge into the name as it is stored.
	target = frappe.db.get_value("UOM", new)
	if target and frappe.db.get_value("UOM", old, "must_be_whole_number"):
		frappe.db.set_value("UOM", target, "must_be_whole_number", 1)
	rename_doc(
		"UOM",
		old,
		target or new,
		merge=bool(target),
		ignore_permissions=True,
		show_alert=False,
		rebuild_search=False,
	)


def setup_customer_groups() -> None:
	"""Runs after the setup wizard, at install on a site already set up, and once through a patch on a
	site installed before. Not at install on a new site: the wizard creates the root in its own
	language, and an English root made at install would get the wizard's root and groups under it."""
	create_customer_groups()
	remove_unused_erpnext_customer_groups()


def create_customer_groups() -> None:
	"""A group that exists, renamed or moved by hand, is left as it is."""
	root = frappe.db.get_value(
		"Customer Group", {"is_group": 1, "parent_customer_group": ("is", "not set")}, "name"
	)
	if not root:
		# A site without the wizard (CI).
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


# What delete_doc raises for a record still in use or with records under it.
_KEPT = (frappe.LinkExistsError, NestedSetChildExistsError)


def remove_unused_erpnext_customer_groups() -> None:
	language = frappe.db.get_single_value("System Settings", "language") or "en"
	names = {name for group in ERPNEXT_DEFAULT_CUSTOMER_GROUPS for name in (group, _(group, lang=language))}
	for group in sorted(names - set(CUSTOMER_GROUPS)):
		if not frappe.db.exists("Customer Group", group):
			continue
		# Links (customer, pricing rule, POS profile, settings...) and groups under it are found by
		# delete_doc: keep the group.
		frappe.db.savepoint("remove_customer_group")
		try:
			frappe.delete_doc("Customer Group", group, ignore_permissions=True)
		except _KEPT:
			frappe.db.rollback(save_point="remove_customer_group")
			frappe.clear_last_message()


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
