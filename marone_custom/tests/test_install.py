import frappe
from frappe import _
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
		French name is the site's own translation: a site without compiled translations (CI) keeps the
		English one."""
		from marone_custom.install import create_customer_groups, remove_unused_erpnext_customer_groups
		from marone_custom.tests.test_role_matrix import _get_or_insert, _tree_leaf

		frappe.db.savepoint("test_customer_groups")
		try:
			frappe.db.set_single_value("System Settings", "language", "fr")
			create_customer_groups()
			root = frappe.db.get_value(
				"Customer Group", {"is_group": 1, "parent_customer_group": ("is", "not set")}, "name"
			)
			government = _("Government", lang="fr")
			for group in ("Individual", government, "Commercial"):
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
			remove_unused_erpnext_customer_groups()
			self.assertFalse(frappe.db.exists("Customer Group", "Individual"))
			self.assertFalse(frappe.db.exists("Customer Group", government))
			self.assertTrue(frappe.db.exists("Customer Group", "Commercial"))
			# Keeping it is not an error: no « cannot delete » message for the user.
			self.assertEqual(len(frappe.local.message_log), messages)
		finally:
			frappe.db.rollback(save_point="test_customer_groups")

	def test_wizard_never_fails_on_the_customer_groups(self):
		from unittest.mock import patch

		from marone_custom import install

		errors = frappe.db.count("Error Log")
		with patch.object(install, "setup_customer_groups", side_effect=frappe.ValidationError):
			install.after_setup_wizard({})
		self.assertEqual(frappe.db.count("Error Log"), errors + 1)
