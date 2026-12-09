"""The client form and the loyalty fields of sales invoices (CHW-109).

No loyalty programme, no withholding tax, one company: those fields are hidden, with the tax number and
category that ICE, IF and RC replace, rarely used details, and the ways to stop a client other than
« Désactivé ».
"""

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.hooks import _CUSTOMER_HIDDEN, _INVOICE_LOYALTY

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
		for fieldname in _CUSTOMER_HIDDEN:
			self.assertTrue(meta.get_field(fieldname).hidden, fieldname)
		for fieldname in CUSTOMER_VISIBLE:
			self.assertFalse(meta.get_field(fieldname).hidden, fieldname)

	def test_invoices_hide_loyalty_points(self):
		meta = frappe.get_meta("Sales Invoice")
		for fieldname in _INVOICE_LOYALTY:
			self.assertTrue(meta.get_field(fieldname).hidden, fieldname)
		# The other loyalty fields show only once points are redeemed, which the hidden switch prevents.
		for fieldname in ("loyalty_points", "loyalty_amount", "loyalty_redemption_account"):
			self.assertEqual(meta.get_field(fieldname).depends_on, "redeem_loyalty_points")
