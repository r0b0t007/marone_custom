"""Sales are in MAD (CHW-109).

The currency, the price list currency and both exchange rates are hidden on quotes, orders,
delivery notes and invoices; ERPNext fills them by itself. Fictional records, rolled back after
each test (see test_role_matrix).
"""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from marone_custom.tests.test_role_matrix import COMPANY, CUSTOMER, ITEM, _master_data

SALES_DOCTYPES = ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice")
CURRENCY_FIELDS = ("currency", "conversion_rate", "price_list_currency", "plc_conversion_rate")


class TestSalesCurrency(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()
		super().tearDown()

	def test_currency_fields_are_hidden(self):
		for doctype in SALES_DOCTYPES:
			meta = frappe.get_meta(doctype)
			for fieldname in CURRENCY_FIELDS:
				self.assertTrue(meta.get_field(fieldname).hidden, f"{doctype} {fieldname}")

	def test_a_sale_is_filled_in_mad(self):
		"""Nothing to enter: the hidden fields get the company's currency and a rate of 1."""
		warehouse = _master_data()
		item = {"item_code": ITEM, "qty": 1, "rate": 100, "warehouse": warehouse}
		quotation = frappe.get_doc(
			{
				"doctype": "Quotation",
				"quotation_to": "Customer",
				"party_name": CUSTOMER,
				"company": COMPANY,
				"transaction_date": nowdate(),
				"items": [item],
			}
		).insert()
		order = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"customer": CUSTOMER,
				"company": COMPANY,
				"transaction_date": nowdate(),
				"delivery_date": nowdate(),
				"items": [{**item, "delivery_date": nowdate()}],
			}
		).insert()
		for doc in (quotation, order):
			self.assertEqual(
				[doc.currency, doc.conversion_rate, doc.price_list_currency, doc.plc_conversion_rate],
				["MAD", 1, "MAD", 1],
				doc.doctype,
			)
