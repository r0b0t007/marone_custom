"""Customers are billed in MAD, the company currency (CHW-109).

The billing currency is hidden on the customer form and list and left out of the default import
template; a customer without one gets documents in the company currency (the sales forms: see
test_sales_forms). Fictional records, rolled back after each test (see test_role_matrix).
"""

import frappe
from erpnext.accounts.party import get_party_details
from frappe.tests import IntegrationTestCase

from marone_custom.tests.test_role_matrix import COMPANY, CUSTOMER, _master_data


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
