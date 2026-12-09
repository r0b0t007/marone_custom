"""Every quote and order is a sale (CHW-109).

ERPNext's order type (Ventes, Entretien, Panier) is hidden on quotes and sales orders and stays on
its default, « Ventes », which keeps the delivery note on the order.
"""

import frappe
from frappe.tests import IntegrationTestCase


class TestOrderType(IntegrationTestCase):
	def test_order_type_is_hidden(self):
		for doctype in ("Quotation", "Sales Order"):
			field = frappe.get_meta(doctype).get_field("order_type")
			self.assertTrue(field.hidden, doctype)
			self.assertEqual(field.default, "Sales", doctype)
		self.assertFalse(frappe.get_meta("Quotation").get_field("order_type").in_standard_filter)

	def test_new_quote_and_order_are_sales(self):
		for doctype in ("Quotation", "Sales Order"):
			self.assertEqual(frappe.new_doc(doctype).order_type, "Sales", doctype)

	def test_other_order_types_are_refused(self):
		"""Through an API call, for example: « Entretien » would drop the delivery note from the order."""
		for doctype in ("Quotation", "Sales Order"):
			for order_type in ("Maintenance", "Shopping Cart"):
				doc = frappe.new_doc(doctype, order_type=order_type)
				with self.assertRaises(frappe.ValidationError, msg=f"{doctype} {order_type}"):
					doc._validate_selects()
