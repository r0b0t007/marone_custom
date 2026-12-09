"""Customers are billed in MAD, the company currency (CHW-109).

The billing currency is hidden on the customer form and list and left out of the default import
template; a customer without one gets documents in the company currency. On quotes, orders,
delivery notes and invoices, the currency, the price list currency and both exchange rates are
hidden, and shown by the « Devise étrangère » scripts when a document or its price list is in
another currency. Fictional records, rolled back after each test (see test_role_matrix).
"""

import frappe
from erpnext.accounts.party import get_party_details
from frappe.tests import IntegrationTestCase

from marone_custom.tests.test_role_matrix import COMPANY, CUSTOMER, _master_data

SALES_DOCTYPES = ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice")
CURRENCY_FIELDS = ("currency", "conversion_rate", "price_list_currency", "plc_conversion_rate")


class TestCustomerCurrency(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()
		super().tearDown()

	def test_billing_currency_is_hidden(self):
		field = frappe.get_meta("Customer").get_field("default_currency")
		self.assertTrue(field.hidden)
		self.assertFalse(field.in_list_view)
		self.assertFalse(field.in_import_template)

	def test_customer_without_billing_currency_is_billed_in_mad(self):
		_master_data()
		self.assertFalse(frappe.db.get_value("Customer", CUSTOMER, "default_currency"))
		details = get_party_details(
			party=CUSTOMER, party_type="Customer", company=COMPANY, doctype="Sales Invoice"
		)
		self.assertEqual(details.currency, "MAD")

	def test_sales_currency_fields_are_hidden(self):
		for doctype in SALES_DOCTYPES:
			meta = frappe.get_meta(doctype)
			for fieldname in CURRENCY_FIELDS:
				self.assertTrue(meta.get_field(fieldname).hidden, f"{doctype} {fieldname}")

	def test_sales_currency_fields_show_for_another_currency(self):
		"""The form script decides from the document; its behaviour is checked in a browser."""
		for doctype in SALES_DOCTYPES:
			script = frappe.db.get_value(
				"Client Script",
				f"{doctype} - Devise étrangère",
				["dt", "view", "enabled", "script"],
				as_dict=True,
			)
			self.assertEqual((script.dt, script.view, script.enabled), (doctype, "Form", 1), doctype)
			self.assertIn(f'frappe.ui.form.on("{doctype}"', script.script)
			for fieldname in CURRENCY_FIELDS:
				self.assertIn(f'"{fieldname}"', script.script, f"{doctype} {fieldname}")
