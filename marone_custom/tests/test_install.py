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

	def test_unused_english_groups_are_deleted_used_ones_kept(self):
		from marone_custom.install import create_customer_groups, remove_unused_erpnext_customer_groups
		from marone_custom.tests.test_role_matrix import _get_or_insert, _tree_leaf

		create_customer_groups()
		root = frappe.db.get_value(
			"Customer Group", {"is_group": 1, "parent_customer_group": ("is", "not set")}, "name"
		)
		for group in ("Individual", "Commercial"):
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
		try:
			remove_unused_erpnext_customer_groups()
			self.assertFalse(frappe.db.exists("Customer Group", "Individual"))
			self.assertTrue(frappe.db.exists("Customer Group", "Commercial"))
		finally:
			frappe.db.rollback()
