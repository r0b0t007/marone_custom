"""The forms of quotes, orders, delivery notes and invoices (CHW-109).

Sales are in MAD: the currency fields and the amounts in company currency show only when the
document or its price list is in another currency. Unused fields are hidden, and so is the rounding
to the dirham, which always applies. The conditions are JavaScript, evaluated by the form: their
behaviour is checked in a browser.
"""

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.hooks import _SALES_DOCTYPES

# Amounts in company currency, on the document and on its items (parent is the document there), and
# the net amounts, which ERPNext shows only with a discount or taxes included in the price. ERPNext's
# own conditions (rounding, margin, POS payment) are kept after them.
IN_OTHER_CURRENCY = "doc.currency && doc.company && doc.currency != erpnext.get_currency(doc.company)"
NET_SHOWN = "(doc.discount_amount || (doc.taxes || []).some((d) => d.included_in_print_rate))"
COMPANY_CURRENCY_AMOUNTS = {
	"base_total": (IN_OTHER_CURRENCY,),
	"base_net_total": (NET_SHOWN, IN_OTHER_CURRENCY),
	"base_grand_total": (IN_OTHER_CURRENCY,),
	"base_rounded_total": (IN_OTHER_CURRENCY, "!doc.disable_rounded_total"),
	"base_rounding_adjustment": (IN_OTHER_CURRENCY, "!doc.disable_rounded_total"),
	"base_in_words": (IN_OTHER_CURRENCY,),
	"base_discount_amount": (IN_OTHER_CURRENCY,),
	"base_write_off_amount": (IN_OTHER_CURRENCY,),
	"base_paid_amount": (IN_OTHER_CURRENCY, "(doc.is_pos || doc.redeem_loyalty_points)"),
	"net_total": (NET_SHOWN,),
}
ITEM_AMOUNTS = {
	"base_rate": (IN_OTHER_CURRENCY,),
	"base_price_list_rate": (IN_OTHER_CURRENCY,),
	"base_amount": (IN_OTHER_CURRENCY,),
	"base_rate_with_margin": (IN_OTHER_CURRENCY,),
	"net_rate": (NET_SHOWN,),
	"net_amount": (NET_SHOWN,),
	"base_net_rate": (NET_SHOWN, IN_OTHER_CURRENCY),
	"base_net_amount": (NET_SHOWN, IN_OTHER_CURRENCY),
}
OTHER_CURRENCY = f"eval:{IN_OTHER_CURRENCY}"
OTHER_PRICE_LIST_CURRENCY = (
	"eval:doc.price_list_currency && doc.company"
	" && doc.price_list_currency != erpnext.get_currency(doc.company)"
)
ITEM_OWN = {"base_rate_with_margin": "doc.margin_type && doc.price_list_rate && doc.margin_rate_or_amount"}
CONDITIONS = {
	"currency": OTHER_CURRENCY,
	"conversion_rate": OTHER_CURRENCY,
	"base_total_taxes_and_charges": OTHER_CURRENCY,
	"price_list_currency": OTHER_PRICE_LIST_CURRENCY,
	"plc_conversion_rate": OTHER_PRICE_LIST_CURRENCY,
}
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

	def test_company_currency_amounts_show_for_another_currency(self):
		for doctype in _SALES_DOCTYPES:
			for target, conditions, scope in (
				(doctype, COMPANY_CURRENCY_AMOUNTS, "doc."),
				(f"{doctype} Item", ITEM_AMOUNTS, "parent."),
			):
				meta = frappe.get_meta(target)
				for fieldname, parts in conditions.items():
					if not meta.has_field(fieldname):
						continue
					depends_on = meta.get_field(fieldname).depends_on
					self.assertTrue(depends_on.startswith("eval:"), f"{target} {fieldname}")
					for part in parts:
						# On an item, the document's currency and taxes are the parent's.
						if target != doctype and part in (IN_OTHER_CURRENCY, NET_SHOWN):
							part = part.replace("doc.", scope)
						self.assertIn(part, depends_on, f"{target} {fieldname}")
					if target != doctype and fieldname in ITEM_OWN:
						self.assertIn(ITEM_OWN[fieldname], depends_on, f"{target} {fieldname}")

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
