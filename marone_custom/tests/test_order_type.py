"""Every quote and order is a sale (CHW-109).

ERPNext's order type (Ventes, Entretien, Panier) is hidden on quotes and sales orders and stays on
its default, « Ventes », which keeps the delivery note on the order. Fictional records, rolled back
after each test (see test_role_matrix).
"""

import re

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from marone_custom.tests.test_role_matrix import COMPANY, CUSTOMER, ITEM, SELLING, _master_data


class TestOrderType(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()
		super().tearDown()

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
		"""Saved from an API call, for example: « Entretien » would drop the delivery note from the
		order. A sale is saved, so the refusal is the order type's."""
		warehouse = _master_data()
		for make in (_quotation, _sales_order):
			self.assertEqual(make(warehouse, "Sales").insert().order_type, "Sales")
			for order_type in ("Maintenance", "Shopping Cart"):
				doc = make(warehouse, order_type)
				with self.assertRaisesRegex(frappe.ValidationError, re.escape(order_type), msg=doc.doctype):
					doc.insert()


def _quotation(warehouse, order_type):
	return frappe.get_doc(
		{
			"doctype": "Quotation",
			"order_type": order_type,
			"quotation_to": "Customer",
			"party_name": CUSTOMER,
			"company": COMPANY,
			"transaction_date": nowdate(),
			"currency": "MAD",
			"selling_price_list": SELLING,
			"items": [{"item_code": ITEM, "qty": 1, "rate": 100, "warehouse": warehouse}],
		}
	)


def _sales_order(warehouse, order_type):
	return frappe.get_doc(
		{
			"doctype": "Sales Order",
			"order_type": order_type,
			"customer": CUSTOMER,
			"company": COMPANY,
			"transaction_date": nowdate(),
			"delivery_date": nowdate(),
			"currency": "MAD",
			"selling_price_list": SELLING,
			"set_warehouse": warehouse,
			"items": [
				{
					"item_code": ITEM,
					"qty": 1,
					"rate": 100,
					"delivery_date": nowdate(),
					"warehouse": warehouse,
				}
			],
		}
	)
