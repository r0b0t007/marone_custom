import frappe
from frappe.permissions import reset_perms

# The first role matrix (CHW-110, never merged) was exported as fixtures. Sites that synced it (test
# and dev sites) keep its 153 permlevel Property Setters, some on Table and input fields, and its
# Custom DocPerm on Dossier Importation and Type Frais Importation, which trade_import guards with
# its own role. The role matrix engine of fake_company_brand only removes the setters it made (marked
# with its module), so the exported ones go here, by name, once; the engine makes again the ones the
# matrix still asks for, at the end of the same migrate. A setter changed since (module or system
# flag set) is left alone.
EXPORTED = {
	"Delivery Note": (
		"amount_eligible_for_commission",
		"base_discount_amount",
		"base_grand_total",
		"base_in_words",
		"base_net_total",
		"base_rounded_total",
		"base_rounding_adjustment",
		"base_total",
		"base_total_taxes_and_charges",
		"discount_amount",
		"grand_total",
		"in_words",
		"net_total",
		"rounded_total",
		"rounding_adjustment",
		"taxes",
		"total",
		"total_commission",
		"total_taxes_and_charges",
	),
	"Delivery Note Item": (
		"amount",
		"base_amount",
		"base_net_amount",
		"base_net_rate",
		"base_price_list_rate",
		"base_rate",
		"base_rate_with_margin",
		"billed_amt",
		"discount_amount",
		"distributed_discount_amount",
		"incoming_rate",
		"mapped_additional_discount_amount",
		"net_amount",
		"net_rate",
		"price_list_rate",
		"rate",
		"rate_with_margin",
		"stock_uom_rate",
	),
	"Item": (
		"last_purchase_rate",
		"valuation_rate",
	),
	"Packed Item": (
		"incoming_rate",
		"rate",
	),
	"Purchase Receipt": (
		"base_discount_amount",
		"base_grand_total",
		"base_in_words",
		"base_net_total",
		"base_rounded_total",
		"base_rounding_adjustment",
		"base_taxes_and_charges_added",
		"base_taxes_and_charges_deducted",
		"base_total",
		"base_total_taxes_and_charges",
		"discount_amount",
		"grand_total",
		"in_words",
		"net_total",
		"rounded_total",
		"rounding_adjustment",
		"taxes",
		"taxes_and_charges_added",
		"taxes_and_charges_deducted",
		"total",
		"total_taxes_and_charges",
	),
	"Purchase Receipt Item": (
		"amount",
		"amount_difference_with_purchase_invoice",
		"base_amount",
		"base_net_amount",
		"base_net_rate",
		"base_price_list_rate",
		"base_rate",
		"base_rate_with_margin",
		"billed_amt",
		"discount_amount",
		"distributed_discount_amount",
		"item_tax_amount",
		"landed_cost_voucher_amount",
		"mapped_additional_discount_amount",
		"net_amount",
		"net_rate",
		"price_list_rate",
		"rate",
		"rate_with_margin",
		"rm_supp_cost",
		"sales_incoming_rate",
		"stock_uom_rate",
		"valuation_rate",
	),
	"Quotation Item": (
		"gross_profit",
		"valuation_rate",
	),
	"Sales Invoice Item": ("incoming_rate",),
	"Sales Order": (
		"advance_paid",
		"amount_eligible_for_commission",
		"base_discount_amount",
		"base_grand_total",
		"base_in_words",
		"base_net_total",
		"base_rounded_total",
		"base_rounding_adjustment",
		"base_total",
		"base_total_taxes_and_charges",
		"discount_amount",
		"grand_total",
		"in_words",
		"loyalty_amount",
		"net_total",
		"rounded_total",
		"rounding_adjustment",
		"taxes",
		"total",
		"total_commission",
		"total_taxes_and_charges",
	),
	"Sales Order Item": (
		"amount",
		"base_amount",
		"base_net_amount",
		"base_net_rate",
		"base_price_list_rate",
		"base_rate",
		"base_rate_with_margin",
		"billed_amt",
		"blanket_order_rate",
		"discount_amount",
		"distributed_discount_amount",
		"gross_profit",
		"mapped_additional_discount_amount",
		"net_amount",
		"net_rate",
		"price_list_rate",
		"rate",
		"rate_with_margin",
		"stock_uom_rate",
		"valuation_rate",
	),
	"Stock Entry": (
		"additional_costs",
		"total_additional_costs",
		"total_amount",
		"total_incoming_value",
		"total_outgoing_value",
		"value_difference",
	),
	"Stock Entry Detail": (
		"additional_cost",
		"amount",
		"basic_amount",
		"basic_rate",
		"customer_provided_item_cost",
		"landed_cost_voucher_amount",
		"valuation_rate",
	),
	"Stock Ledger Entry": (
		"incoming_rate",
		"outgoing_rate",
		"stock_value",
		"stock_value_difference",
		"valuation_rate",
	),
	"Stock Reconciliation": ("difference_amount",),
	"Stock Reconciliation Item": (
		"amount",
		"amount_difference",
		"current_amount",
		"current_valuation_rate",
		"valuation_rate",
	),
}
IMPORT_DOCTYPES = ("Dossier Importation", "Type Frais Importation")
MATRIX_ROLES = ("Direction", "Gestionnaire", "Commercial", "Magasinier", "Propriétaire", "Comptable")


def execute():
	# without the engine nothing would rebuild the hidden fields: stop the migrate instead
	try:
		from fake_company_brand.role_matrix import apply_matrices
	except ImportError:
		raise Exception(
			"marone_custom needs fake_company_brand with its role matrix engine (CHW-110): "
			"update fake_company_brand before migrating."
		) from None
	for doctype, fieldnames in EXPORTED.items():
		for fieldname in fieldnames:
			name = frappe.db.get_value(
				"Property Setter",
				{
					"doc_type": doctype,
					"field_name": fieldname,
					"property": "permlevel",
					"is_system_generated": 0,
					"module": ("is", "not set"),
				},
			)
			if name:
				frappe.delete_doc("Property Setter", name, ignore_permissions=True, force=True)
		frappe.clear_cache(doctype=doctype)

	# the exported rows gave these DocTypes custom permissions: back to trade_import's own
	for doctype in IMPORT_DOCTYPES:
		if frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": ("in", MATRIX_ROLES)}):
			reset_perms(doctype)
			frappe.clear_cache(doctype=doctype)
