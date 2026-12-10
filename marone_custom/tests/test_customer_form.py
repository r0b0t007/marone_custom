"""The client form, and loyalty points and withholding tax on sales invoices (CHW-109).

No loyalty programme, no withholding tax, one company: those fields are hidden, with the tax number
(ICE, IF and RC are the Moroccan identifiers; the ICE the import had put in it moved to the ICE field),
the tax category, rarely used details, and the ways to stop a client other than « Désactivé ».
"""

import json
from pathlib import Path

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.tests.test_role_matrix import CUSTOMER, _master_data

# Written out, not taken from hooks.py, so that a field dropped there fails here.
CUSTOMER_HIDDEN = (
	"loyalty_points_tab",
	"tax_id",
	"tax_category",
	"tax_withholding_group",
	"tax_withholding_category",
	"internal_customer_section",
	"companies",
	"company_restrictions_section",
	"alias",
	"gender",
	"market_segment",
	"industry",
	"language",
	"is_frozen",
	"block_customer_section",
)
# Asked to stay: the Moroccan identifiers, sales team (order rules use it), credit limits, portal,
# point of sale and supplier numbers, CRM links, website and notes, « Désactivé ». For the roles that
# manage clients: the Commercial (writes clients) and the Magasinier (reads them) do not see the tabs
# that hold most of them (client script).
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
		for fieldname in CUSTOMER_HIDDEN:
			self.assertTrue(meta.get_field(fieldname).hidden, fieldname)
		for fieldname in CUSTOMER_VISIBLE:
			self.assertFalse(meta.get_field(fieldname).hidden, fieldname)

	def test_the_moroccan_identifiers_are_in_the_details_tab(self):
		# The Tax tab is hidden for the Commercial and Magasinier roles; the Commercial still types the ICE
		# of a new client.
		details, in_details = [], False
		for df in frappe.get_meta("Customer").fields:
			if df.fieldtype == "Tab Break":
				in_details = df.fieldname == "details_tab"
			elif in_details:
				details.append(df.fieldname)
		self.assertIn("customer_type", details)
		self.assertEqual(
			details[details.index("customer_type") + 1 :][:3],
			["ice", "identifiant_fiscal", "registre_commerce"],
		)

	def test_the_commercial_and_magasinier_roles_see_fewer_client_tabs(self):
		# The script names ERPNext's tabs: one renamed or dropped by ERPNext would silently show again.
		script = frappe.get_doc("Client Script", "Customer - Onglets du commercial")
		self.assertTrue(script.enabled)
		self.assertEqual((script.dt, script.view), ("Customer", "Form"))
		meta = frappe.get_meta("Customer")
		tabs = (
			"accounting_tab",
			"tax_tab",
			"settings_tab",
			"sales_team_tab",
			"portal_users_tab",
			"more_info_tab",
		)
		for tab in tabs:
			self.assertIn(f'"{tab}"', script.script, tab)
			self.assertEqual(getattr(meta.get_field(tab), "fieldtype", None), "Tab Break", tab)
		# The roles that get the simpler form, by the names the role matrix gives them.
		for role in ("Commercial", "Magasinier"):
			self.assertTrue(frappe.db.exists("Role", role), role)
			self.assertIn(f'"{role}"', script.script, role)

	def test_invoices_hide_loyalty_points_and_withholding_tax(self):
		meta = frappe.get_meta("Sales Invoice")
		for fieldname in ("loyalty_points_redemption", "apply_tds"):
			self.assertTrue(meta.get_field(fieldname).hidden, fieldname)

	def test_the_tax_number_is_hidden_on_sales_documents_and_left_out_of_imports(self):
		# ERPNext's own switch hides it on orders, delivery notes and invoices and stops printing it.
		matrix = json.loads(Path(frappe.get_app_path("marone_custom", "role_matrix.json")).read_text("utf-8"))
		self.assertEqual(matrix["settings"]["Selling Settings"]["hide_tax_id"], 1)
		self.assertFalse(frappe.get_meta("Customer").get_field("tax_id").in_import_template)

	def test_the_ice_moves_from_the_tax_number(self):
		from marone_custom.patches.v0_1 import move_ice_from_tax_id

		_master_data()
		frappe.db.savepoint("move_ice")
		try:
			frappe.db.set_value(
				"Customer", CUSTOMER, {"tax_id": "001 234567 000089", "ice": None, "customer_details": None}
			)
			move_ice_from_tax_id.execute()
			self.assertEqual(
				frappe.db.get_value("Customer", CUSTOMER, ["ice", "tax_id"]), ("001234567000089", None)
			)
			self.assertTrue(
				frappe.db.exists(
					"Comment",
					{"reference_doctype": "Customer", "reference_name": CUSTOMER, "comment_type": "Info"},
				)
			)
			# Not 15 digits: kept in the notes, not printed as an ICE.
			frappe.db.set_value(
				"Customer",
				CUSTOMER,
				{"tax_id": "0012345670000890", "ice": None, "customer_details": "Exemple"},
			)
			move_ice_from_tax_id.execute()
			ice, tax_id, details = frappe.db.get_value(
				"Customer", CUSTOMER, ["ice", "tax_id", "customer_details"]
			)
			self.assertFalse(ice)
			self.assertIsNone(tax_id)
			self.assertEqual(details, "Exemple\nICE à corriger : 0012345670000890")
			# A client that has an ICE keeps it.
			frappe.db.set_value("Customer", CUSTOMER, {"tax_id": "IF 12345", "ice": "009876543000021"})
			move_ice_from_tax_id.execute()
			self.assertEqual(
				frappe.db.get_value("Customer", CUSTOMER, ["ice", "tax_id"]), ("009876543000021", "IF 12345")
			)
		finally:
			frappe.db.rollback(save_point="move_ice")
