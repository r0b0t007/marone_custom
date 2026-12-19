"""The forms of quotes, orders, delivery notes and invoices (CHW-109).

Sales are in MAD. ERPNext shows the exchange rates and the amounts in company currency only for
another currency; the currency itself and the taxes total in company currency are given the same
condition here. Unused fields are hidden, and so is the rounding to the dirham, which always applies.
The conditions are JavaScript, evaluated by the form: their behaviour is checked in a browser.
"""

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.hooks import _SALES_DOCTYPES

OTHER_CURRENCY = "eval:doc.currency && doc.company && doc.currency != erpnext.get_currency(doc.company)"
CONDITIONS = {"currency": OTHER_CURRENCY, "base_total_taxes_and_charges": OTHER_CURRENCY}
# Shown or hidden by ERPNext's form for another currency: neither hidden nor given a condition here,
# or ERPNext could not show them.
LEFT_TO_ERPNEXT = (
	"conversion_rate",
	"price_list_currency",
	"plc_conversion_rate",
	"base_total",
	"base_grand_total",
	"base_rounded_total",
	"base_in_words",
)
HIDDEN = (
	"scan_barcode",
	"incoterm",
	"tax_category",
	"coupon_code",
	"referral_sales_partner",
	"competitors",
	"utm_source",
	"utm_medium",
	"utm_campaign",
	"utm_content",
	"supplier_quotation",
	"rounding_adjustment",
	"disable_rounded_total",
	"sec_tax_breakup",
)
# Asked to stay: prospects get quotes, delivery rules wait for the owner, totals stay rounded.
VISIBLE = ("quotation_to", "shipping_rule", "rounded_total", "grand_total", "selling_price_list")


class TestSalesForms(IntegrationTestCase):
	def test_currency_fields_show_for_another_currency(self):
		for doctype in _SALES_DOCTYPES:
			meta = frappe.get_meta(doctype)
			for fieldname, condition in CONDITIONS.items():
				field = meta.get_field(fieldname)
				self.assertEqual(field.depends_on, condition, f"{doctype} {fieldname}")
				# Hidden, the field could not show for another currency.
				self.assertFalse(field.hidden, f"{doctype} {fieldname}")

	def test_erpnext_decides_the_other_amounts(self):
		for doctype in _SALES_DOCTYPES:
			meta = frappe.get_meta(doctype)
			for fieldname in LEFT_TO_ERPNEXT:
				self.assertFalse(meta.get_field(fieldname).hidden, f"{doctype} {fieldname}")
		# No other condition on these forms or their items: ERPNext's own show and hide decides.
		doctypes = [*_SALES_DOCTYPES, *(f"{doctype} Item" for doctype in _SALES_DOCTYPES)]
		conditions = frappe.get_all(
			"Property Setter",
			filters={"doc_type": ["in", doctypes], "property": "depends_on"},
			pluck="name",
		)
		expected = {
			f"{doctype}-{fieldname}-depends_on" for doctype in _SALES_DOCTYPES for fieldname in CONDITIONS
		}
		self.assertEqual(
			set(conditions),
			expected
			| {
				"Quotation-customer_name-depends_on",
				"Quotation-terms_tab-depends_on",
				"Sales Order-payment_schedule_section-depends_on",
				"Delivery Note-terms_tab-depends_on",
				"Sales Invoice-pricing_rule_details-depends_on",
			},
		)

	def test_unused_fields_are_hidden(self):
		for doctype in _SALES_DOCTYPES:
			meta = frappe.get_meta(doctype)
			for fieldname in HIDDEN:
				if meta.has_field(fieldname):
					self.assertTrue(meta.get_field(fieldname).hidden, f"{doctype} {fieldname}")
			for fieldname in VISIBLE:
				if meta.has_field(fieldname):
					self.assertFalse(meta.get_field(fieldname).hidden, f"{doctype} {fieldname}")

	def test_quote_customer_name_shows_for_a_prospect(self):
		self.assertEqual(
			frappe.get_meta("Quotation").get_field("customer_name").depends_on,
			"eval:doc.customer_name && doc.customer_name !== doc.party_name",
		)

	def test_the_first_currency_scripts_are_removed(self):
		from marone_custom.patches.v0_1 import drop_currency_scripts

		frappe.db.savepoint("drop_currency_scripts")
		try:
			frappe.get_doc(
				{
					"doctype": "Property Setter",
					"doctype_or_field": "DocField",
					"doc_type": "Sales Invoice",
					"field_name": "conversion_rate",
					"property": "hidden",
					"property_type": "Check",
					"value": "1",
				}
			).insert(ignore_permissions=True)
			frappe.get_doc(
				{
					"doctype": "Client Script",
					"__newname": "Sales Invoice - Devise étrangère",
					"dt": "Sales Invoice",
					"view": "Form",
					"enabled": 1,
					"script": "// first version",
				}
			).insert(ignore_permissions=True)
			drop_currency_scripts.execute()
			self.assertFalse(frappe.db.exists("Property Setter", "Sales Invoice-conversion_rate-hidden"))
			self.assertFalse(frappe.db.exists("Client Script", "Sales Invoice - Devise étrangère"))
			self.assertFalse(frappe.get_meta("Sales Invoice").get_field("conversion_rate").hidden)
		finally:
			frappe.db.rollback(save_point="drop_currency_scripts")
			frappe.clear_cache(doctype="Sales Invoice")
