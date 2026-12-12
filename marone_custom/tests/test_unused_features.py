"""Features MarOne does not use are hidden on the forms; the ones it keeps stay (CHW-109)."""

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.hooks import _UNUSED_HIDDEN

# Kept on the owner's answer (2026-12-12): own trucks, sales partners, automatic repetition,
# delivery-fee rules; withholding tax on purchases waits for the accountant.
KEPT = {
	"Delivery Note": ("transporter", "vehicle_no", "driver"),
	"Customer": ("default_sales_partner", "sales_team"),
	"Item": ("grant_commission", "country_of_origin", "customs_tariff_number", "supplier_items"),
	"Sales Order": ("auto_repeat", "shipping_rule"),
	"Purchase Invoice": ("apply_tds",),
	"Purchase Order": ("incoterm",),
}


class TestUnusedFeatures(IntegrationTestCase):
	def test_unused_features_are_hidden(self):
		for doctype, fields in _UNUSED_HIDDEN.items():
			meta = frappe.get_meta(doctype)
			for fieldname in fields:
				self.assertTrue(meta.has_field(fieldname), f"{doctype} has no {fieldname}")
				self.assertTrue(meta.get_field(fieldname).hidden, f"{doctype} {fieldname}")

	def test_kept_features_stay_visible(self):
		for doctype, fields in KEPT.items():
			meta = frappe.get_meta(doctype)
			for fieldname in fields:
				self.assertFalse(meta.get_field(fieldname).hidden, f"{doctype} {fieldname}")
