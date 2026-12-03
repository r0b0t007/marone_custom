import frappe

# The first role matrix (CHW-110, never merged) was exported as fixtures, and sites that synced it
# (test and dev sites) kept 153 permlevel Property Setters on these DocTypes, some on Table and input
# fields. The role matrix engine of fake_company_brand now owns permlevel setters (marked with its
# module) and only removes its own, so the exported ones go here, once. Setters the matrix still asks
# for are made again by the engine right after the patches, at the end of the same migrate.
EXPORTED_ON = (
	"Delivery Note",
	"Delivery Note Item",
	"Item",
	"Packed Item",
	"Purchase Receipt",
	"Purchase Receipt Item",
	"Quotation Item",
	"Sales Invoice Item",
	"Sales Order",
	"Sales Order Item",
	"Stock Entry",
	"Stock Entry Detail",
	"Stock Ledger Entry",
	"Stock Reconciliation",
	"Stock Reconciliation Item",
)


def execute():
	for name in frappe.get_all(
		"Property Setter",
		filters={
			"property": "permlevel",
			"doc_type": ("in", EXPORTED_ON),
			"is_system_generated": 0,
			"module": ("is", "not set"),
		},
		pluck="name",
	):
		frappe.delete_doc("Property Setter", name, ignore_permissions=True, force=True)
	for doctype in EXPORTED_ON:
		frappe.clear_cache(doctype=doctype)
