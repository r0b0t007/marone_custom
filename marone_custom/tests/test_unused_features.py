"""Features MarOne does not use are hidden on the forms; the ones it keeps stay (CHW-109)."""

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.hooks import _UNUSED_HIDDEN

# Kept on the owner's answer (2026-12-12): own trucks, sales partners, automatic repetition (orders
# only since 2026-12-14; invoices lost it on 2026-12-19), delivery-fee rules; withholding tax on
# purchases waits for the accountant.
KEPT = {
	"Delivery Note": (
		"transporter",
		"vehicle_no",
		"driver",
		"delivery_trip",
		"lr_no",
		"instructions",
		"print_without_amount",
		"set_warehouse",
	),
	"Delivery Note Item": ("warehouse", "actual_qty", "against_sales_order"),
	"Customer": ("default_sales_partner", "sales_team"),
	"Item": ("grant_commission", "country_of_origin", "customs_tariff_number", "supplier_items"),
	# (an order's sales partner and team follow ERPNext's switch in Selling Settings,
	# « enable_tracking_sales_commissions »)
	"Sales Order": ("auto_repeat", "shipping_rule", "set_warehouse"),
	"Sales Order Item": ("delivery_date", "warehouse", "actual_qty", "delivered_qty", "grant_commission"),
	"Purchase Invoice": ("apply_tds",),
	"Purchase Order": ("incoterm",),
	# the quote's line keeps the stock available
	"Quotation Item": ("actual_qty",),
	# the invoice keeps its accounts, credit notes, advances and terms (owner, 2026-12-19)
	"Sales Invoice": (
		"debit_to",
		"is_return",
		"return_against",
		"advances",
		"payment_terms_template",
		"terms",
	),
	"Sales Invoice Item": ("income_account", "sales_order", "delivery_note"),
}


def _fields_with_holders(doctype):
	"""Each field of the form with the tab and the section that hold it."""
	tab = section = None
	for df in frappe.get_meta(doctype).fields:
		if df.fieldtype == "Tab Break":
			tab, section = df, None
		elif df.fieldtype == "Section Break":
			section = df
		yield df, tab, section


class TestUnusedFeatures(IntegrationTestCase):
	def test_unused_features_are_hidden(self):
		for doctype, fields in _UNUSED_HIDDEN.items():
			meta = frappe.get_meta(doctype)
			for fieldname in fields:
				self.assertTrue(meta.has_field(fieldname), f"{doctype} has no {fieldname}")
				self.assertTrue(meta.get_field(fieldname).hidden, f"{doctype} {fieldname}")

	def test_hidden_sections_hold_nothing_required_or_kept(self):
		# An ERPNext update could move an always-required (reqd, no default) or kept field into a
		# section hidden here. Fields required only under a condition or at submit are not caught.
		for doctype, fields in _UNUSED_HIDDEN.items():
			kept = set(KEPT.get(doctype, ()))
			for df, tab, section in _fields_with_holders(doctype):
				if df.fieldtype in ("Tab Break", "Section Break"):
					continue
				holder = next((h for h in (section, tab) if h and h.fieldname in fields), None)
				if not holder:
					continue
				where = f"{doctype} {df.fieldname} in hidden {holder.fieldname}"
				self.assertFalse(df.reqd and not df.default, where)
				self.assertNotIn(df.fieldname, kept, where)

	def test_terms_show_once_filled_and_only_orders_repeat(self):
		with_payment_terms = "eval:doc.tc_name || doc.payment_terms_template || doc.terms"
		for doctype, tab, condition in (
			("Quotation", "terms_tab", with_payment_terms),
			("Sales Order", "payment_schedule_section", with_payment_terms),
			# a delivery note has no payment terms
			("Delivery Note", "terms_tab", "eval:doc.tc_name || doc.terms"),
		):
			terms = frappe.get_meta(doctype).get_field(tab)
			self.assertFalse(terms.hidden, doctype)
			self.assertEqual(terms.depends_on, condition, doctype)
		self.assertFalse(frappe.get_meta("Quotation").allow_auto_repeat)
		self.assertFalse(frappe.get_meta("Delivery Note").allow_auto_repeat)
		self.assertFalse(frappe.get_meta("Sales Invoice").allow_auto_repeat)
		rules = frappe.get_meta("Sales Invoice").get_field("pricing_rule_details")
		self.assertFalse(rules.hidden)
		self.assertEqual(rules.depends_on, "eval:(doc.pricing_rules || []).length")
		self.assertTrue(frappe.get_meta("Sales Order").allow_auto_repeat)

	def test_kept_features_stay_visible(self):
		# neither the field nor the section or tab that holds it
		for doctype, fields in KEPT.items():
			holders = {df.fieldname: (df, tab, section) for df, tab, section in _fields_with_holders(doctype)}
			for fieldname in fields:
				self.assertIn(fieldname, holders, f"{doctype} has no {fieldname}")
				for df in holders[fieldname]:
					if df:
						self.assertFalse(df.hidden, f"{doctype} {fieldname}: {df.fieldname} is hidden")
