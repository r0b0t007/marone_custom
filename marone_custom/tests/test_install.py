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
