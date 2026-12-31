import frappe
from frappe.tests import IntegrationTestCase


class TestInstall(IntegrationTestCase):
	def test_app_is_installed(self):
		self.assertIn("marone_custom", frappe.get_installed_apps())

	def test_required_apps_are_installed(self):
		installed = frappe.get_installed_apps()
		for app in ["erpnext", "hrms", "morocco_localization", "trade_import", "fake_company_brand"]:
			self.assertIn(app, installed)

	def test_after_install_sets_french(self):
		from marone_custom.install import after_install

		previous = frappe.db.get_single_value("System Settings", "language")
		try:
			frappe.db.set_single_value("System Settings", "language", "en")
			after_install()
			self.assertEqual(frappe.db.get_single_value("System Settings", "language"), "fr")
		finally:
			frappe.db.set_single_value("System Settings", "language", previous)

	def test_customer_groups_by_trade(self):
		from marone_custom.install import CUSTOMER_GROUPS, setup_customer_groups

		setup_customer_groups()
		setup_customer_groups()
		root = frappe.db.get_value(
			"Customer Group", {"is_group": 1, "parent_customer_group": ("is", "not set")}, "name"
		)
		for group in CUSTOMER_GROUPS:
			self.assertEqual(
				frappe.db.get_value("Customer Group", group, ["parent_customer_group", "is_group"]), (root, 0)
			)
		self.assertEqual(
			frappe.db.count("Customer Group", {"name": ("in", CUSTOMER_GROUPS)}), len(CUSTOMER_GROUPS)
		)

	def test_unused_wizard_groups_are_deleted_used_ones_kept(self):
		"""In English and in the site's language (a wizard run in French names them in French). The
		French name comes from a stand-in translation: a site without compiled translations (CI) has
		none, and the site's own would make the test agree with the code by construction."""
		from unittest.mock import patch

		from marone_custom import install
		from marone_custom.install import create_customer_groups, remove_unused_erpnext_customer_groups
		from marone_custom.tests.test_role_matrix import _get_or_insert, _tree_leaf

		french = {"Government": "Gouvernement"}

		def translate(text, lang=None):
			return french.get(text, text) if lang == "fr" else text

		frappe.db.savepoint("test_customer_groups")
		try:
			frappe.db.set_single_value("System Settings", "language", "fr")
			create_customer_groups()
			root = frappe.db.get_value(
				"Customer Group", {"is_group": 1, "parent_customer_group": ("is", "not set")}, "name"
			)
			for group in ("Individual", "Gouvernement", "Commercial"):
				_get_or_insert(
					"Customer Group", group, {"customer_group_name": group, "parent_customer_group": root}
				)
			_get_or_insert(
				"Customer",
				"_Test CG Client",
				{
					"customer_name": "_Test CG Client",
					"customer_group": "Commercial",
					"territory": _tree_leaf("Territory", "All Territories", "_Test CG Territoire"),
				},
			)
			messages = len(frappe.local.message_log)
			with patch.object(install, "_", side_effect=translate):
				remove_unused_erpnext_customer_groups()
			self.assertFalse(frappe.db.exists("Customer Group", "Individual"))
			self.assertFalse(frappe.db.exists("Customer Group", "Gouvernement"))
			self.assertTrue(frappe.db.exists("Customer Group", "Commercial"))
			# Keeping it is not an error: no « cannot delete » message for the user.
			self.assertEqual(len(frappe.local.message_log), messages)
		finally:
			frappe.db.rollback(save_point="test_customer_groups")

	def test_wizard_never_fails_on_the_customer_groups(self):
		from unittest.mock import patch

		from marone_custom import install

		errors = frappe.db.count("Error Log")
		with (
			patch.object(install, "setup_customer_groups", side_effect=frappe.ValidationError),
			patch.object(install, "rename_default_uom_or_log") as rename,
			# logs the companies without a default sales template, whatever the site has
			patch.object(install, "disable_other_sales_tva"),
		):
			install.after_setup_wizard({})
		# the unit is renamed even when the groups fail
		rename.assert_called_once()
		self.assertEqual(frappe.db.count("Error Log"), errors + 1)

	def test_subscriptions_are_turned_off_with_erpnexts_switch(self):
		from erpnext.accounts.doctype.accounts_settings.accounts_settings import toggle_subscription_sections

		from marone_custom.install import turn_off_subscriptions

		frappe.db.savepoint("test_subscriptions")
		try:
			frappe.db.set_single_value("Accounts Settings", "enable_subscription", 1)
			toggle_subscription_sections(hide=False)
			self.assertFalse(frappe.get_meta("Sales Invoice").get_field("subscription_section").hidden)
			turn_off_subscriptions()
			self.assertFalse(frappe.db.get_single_value("Accounts Settings", "enable_subscription"))
			for doctype in ("Sales Invoice", "Purchase Invoice", "Payment Request"):
				self.assertTrue(frappe.get_meta(doctype).get_field("subscription_section").hidden, doctype)
		finally:
			frappe.db.rollback(save_point="test_subscriptions")
			for doctype in ("Sales Invoice", "Purchase Invoice", "Payment Request"):
				frappe.clear_cache(doctype=doctype)

	def test_only_the_default_sales_tax_template_stays_enabled(self):
		"""On fictional companies: the one with a default keeps only it, the one without keeps all its
		templates and is logged."""
		from marone_custom.install import disable_other_sales_tva
		from marone_custom.patches.v0_1 import disable_other_sales_tva as patch

		template = "Sales Taxes and Charges Template"

		def company(name, abbr):
			if not frappe.db.exists("Company", name):
				frappe.get_doc(
					{
						"doctype": "Company",
						"company_name": name,
						"abbr": abbr,
						"default_currency": "MAD",
						"country": "Morocco",
					}
				).insert(ignore_permissions=True)
			# whatever ERPNext made for the country: out of the way
			for existing in frappe.get_all(template, {"company": name}, pluck="name"):
				frappe.db.set_value(template, existing, {"is_default": 0, "disabled": 1})
			parent = frappe.db.get_value(
				"Account", {"company": name, "is_group": 1, "root_type": "Liability"}, order_by="lft desc"
			)
			account = frappe.db.get_value("Account", {"company": name, "account_name": "_Test TVA"}) or (
				frappe.get_doc(
					{
						"doctype": "Account",
						"account_name": "_Test TVA",
						"company": name,
						"parent_account": parent,
						"account_type": "Tax",
					}
				)
				.insert(ignore_permissions=True)
				.name
			)
			return name, account

		def make(company_and_account, title, rate, is_default=0):
			name, account = company_and_account
			row = {"charge_type": "On Net Total", "account_head": account, "rate": rate, "description": "TVA"}
			return (
				frappe.get_doc(
					{
						"doctype": template,
						"title": title,
						"company": name,
						"is_default": is_default,
						"taxes": [row],
					}
				)
				.insert(ignore_permissions=True)
				.name
			)

		frappe.db.savepoint("test_sales_tva")
		try:
			# a new company makes its warehouses; ERPNext's setup wizard creates this type, a CI site
			# has none
			if not frappe.db.exists("Warehouse Type", "Transit"):
				frappe.get_doc({"doctype": "Warehouse Type", "name": "Transit"}).insert(
					ignore_permissions=True
				)
			with_default = company("_Test TVA Install A", "_TTIA")
			without_default = company("_Test TVA Install B", "_TTIB")
			default = make(with_default, "_Test TVA 20", 20, is_default=1)
			other = make(with_default, "_Test TVA 14", 14)
			kept = [make(without_default, "_Test TVA 20 B", 20), make(without_default, "_Test TVA 10 B", 10)]
			logged = frappe.db.count("Error Log")

			disable_other_sales_tva()
			self.assertEqual(frappe.db.get_value(template, other, "disabled"), 1)
			self.assertEqual(frappe.db.get_value(template, default, "disabled"), 0)
			self.assertEqual([frappe.db.get_value(template, name, "disabled") for name in kept], [0, 0])
			self.assertGreater(frappe.db.count("Error Log"), logged)
			# the patch runs the same, and twice changes nothing
			frappe.db.set_value(template, other, "disabled", 0)
			patch.execute()
			patch.execute()
			self.assertEqual(frappe.db.get_value(template, other, "disabled"), 1)
			self.assertEqual(frappe.db.get_value(template, default, "disabled"), 0)
		finally:
			# the companies and their accounts, whatever happened: nothing left for the next tests
			frappe.db.rollback(save_point="test_sales_tva")
