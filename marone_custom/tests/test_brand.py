"""The tenant brand (CHW-123): the fixture of Fake Company Brand Settings and the images it points to."""

import os

import frappe
from frappe.tests import IntegrationTestCase

SETTINGS = "Fake Company Brand Settings"
ASSET_PREFIX = "/assets/marone_custom/"
URL_FIELDS = ("logo_fond_clair", "logo_fond_sombre", "symbole", "favicon")


class TestTenantBrand(IntegrationTestCase):
	def test_fixture_values_are_on_the_site(self):
		settings = frappe.get_single(SETTINGS)
		self.assertEqual(settings.nom_application, "Marone Gestion")
		self.assertEqual(settings.couleur_principale.upper(), "#BE3343")
		self.assertTrue(settings.masquer_powered_by)
		# Flow stays hidden (CHW-386)
		self.assertFalse(settings.afficher_flow)
		self.assertEqual(frappe.db.get_single_value("System Settings", "app_name"), "Marone Gestion")
		self.assertEqual(frappe.db.get_single_value("Navbar Settings", "app_logo"), settings.symbole)

	def test_images_ship_with_the_app(self):
		settings = frappe.get_single(SETTINGS)
		for field in URL_FIELDS:
			url = settings.get(field)
			with self.subTest(field=field):
				self.assertTrue(url.startswith(ASSET_PREFIX), url)
				path = frappe.get_app_path("marone_custom", "public", url.removeprefix(ASSET_PREFIX))
				self.assertTrue(os.path.isfile(path), path)
