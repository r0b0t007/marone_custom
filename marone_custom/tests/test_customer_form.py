"""The client form, and loyalty points and withholding tax on sales invoices (CHW-109).

No loyalty programme, no withholding tax, one company: those fields are hidden, with the tax number
(ICE, IF and RC are the Moroccan identifiers; the ICE the import had put in it moved to the ICE field),
the tax category, rarely used details, and the ways to stop a client other than « Désactivé ».
"""

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.tests.test_role_matrix import CUSTOMER, _master_data

# Written out, not taken from hooks.py, so that a field dropped there fails here.
CUSTOMER_HIDDEN = (
	"loyalty_points_tab",
	"tax_id",
	"tax_category",
	"tax_withholding_group",
	"tax_withholding_category",
	"internal_customer_section",
	"companies",
	"company_restrictions_section",
	"gender",
	"market_segment",
	"industry",
	"language",
	"is_frozen",
	"block_customer_section",
)
# Asked to stay: the Moroccan identifiers, sales team (order rules use it), credit limits, portal,
# point of sale and supplier numbers, CRM links, website and notes, « Désactivé ».
CUSTOMER_VISIBLE = (
	"customer_name",
	"customer_type",
	"customer_group",
	"territory",
	"default_price_list",
	"payment_terms",
	"ice",
	"identifiant_fiscal",
	"registre_commerce",
	"credit_limits",
	"sales_team",
	"portal_users",
	"customer_pos_id",
	"supplier_numbers",
	"lead_name",
	"prospect_name",
	"website",
	"customer_details",
	"disabled",
)


class TestCustomerForm(IntegrationTestCase):
	def test_unused_client_fields_are_hidden(self):
		meta = frappe.get_meta("Customer")
		for fieldname in CUSTOMER_HIDDEN:
			self.assertTrue(meta.get_field(fieldname).hidden, fieldname)
		for fieldname in CUSTOMER_VISIBLE:
			self.assertFalse(meta.get_field(fieldname).hidden, fieldname)

	def test_invoices_hide_loyalty_points_and_withholding_tax(self):
		meta = frappe.get_meta("Sales Invoice")
		for fieldname in ("loyalty_points_redemption", "apply_tds"):
			self.assertTrue(meta.get_field(fieldname).hidden, fieldname)

	def test_sales_documents_hide_the_tax_number(self):
		for doctype in ("Sales Order", "Delivery Note", "Sales Invoice"):
			self.assertTrue(frappe.get_meta(doctype).get_field("tax_id").hidden, doctype)

	def test_the_ice_moves_from_the_tax_number(self):
		from marone_custom.patches.v0_1 import move_ice_from_tax_id

		_master_data()
		frappe.db.savepoint("move_ice")
		try:
			frappe.db.set_value("Customer", CUSTOMER, {"tax_id": "001 234567 000089", "ice": None})
			move_ice_from_tax_id.execute()
			self.assertEqual(
				frappe.db.get_value("Customer", CUSTOMER, ["ice", "tax_id"]), ("001234567000089", None)
			)
			# A client that has an ICE keeps it.
			frappe.db.set_value("Customer", CUSTOMER, {"tax_id": "IF 12345", "ice": "009876543000021"})
			move_ice_from_tax_id.execute()
			self.assertEqual(
				frappe.db.get_value("Customer", CUSTOMER, ["ice", "tax_id"]), ("009876543000021", "IF 12345")
			)
		finally:
			frappe.db.rollback(save_point="move_ice")
