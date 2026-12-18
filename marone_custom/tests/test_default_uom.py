"""ERPNext's default unit « Nos » renamed « Unité » (CHW-109). Fictional units and article, rolled back
after each test."""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom import install
from marone_custom.install import rename_default_uom, rename_default_uom_or_log

OLD = "_Test Nos MC"
NEW = "_Test Unité MC"


class TestDefaultUom(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		self.addCleanup(frappe.db.rollback)
		frappe.get_doc({"doctype": "UOM", "uom_name": OLD, "must_be_whole_number": 1}).insert(
			ignore_permissions=True
		)
		# Under the site's root group when it has one (a site set up by the wizard).
		root = frappe.db.get_value(
			"Item Group", {"is_group": 1, "parent_item_group": ("is", "not set")}, "name"
		)
		group = frappe.get_doc(
			{
				"doctype": "Item Group",
				"item_group_name": "_Test Groupe Unité MC",
				"parent_item_group": root,
				"is_group": 0,
			}
		).insert(ignore_permissions=True)
		self.item = (
			frappe.get_doc(
				{
					"doctype": "Item",
					"item_code": "_Test Article Unité MC",
					"item_group": group.name,
					"stock_uom": OLD,
					"is_stock_item": 0,
				}
			)
			.insert(ignore_permissions=True)
			.name
		)
		frappe.db.set_single_value("Stock Settings", "stock_uom", OLD)

	def assert_renamed(self, new=NEW):
		self.assertFalse(frappe.db.exists("UOM", OLD))
		self.assertEqual(frappe.db.get_value("Item", self.item, "stock_uom"), new)
		self.assertEqual(frappe.db.get_single_value("Stock Settings", "stock_uom"), new)
		self.assertTrue(frappe.db.get_value("UOM", new, "must_be_whole_number"))

	def test_the_unit_is_renamed_with_its_links(self):
		rename_default_uom(OLD, NEW)
		self.assert_renamed()

	def test_a_unit_made_by_hand_is_merged_into(self):
		frappe.get_doc({"doctype": "UOM", "uom_name": NEW, "must_be_whole_number": 0}).insert(
			ignore_permissions=True
		)
		rename_default_uom(OLD, NEW)
		self.assert_renamed()

	def test_a_unit_written_another_way_is_merged_into_as_it_is_stored(self):
		# The database compares names without case: « unité » is the same unit.
		by_hand = NEW.lower()
		frappe.get_doc({"doctype": "UOM", "uom_name": by_hand}).insert(ignore_permissions=True)
		rename_default_uom(OLD, NEW)
		self.assert_renamed(by_hand)

	def test_nothing_happens_once_renamed(self):
		rename_default_uom(OLD, NEW)
		rename_default_uom(OLD, NEW)
		self.assert_renamed()

	def test_the_wizard_patch_and_install_rename_the_tenant_unit(self):
		with (
			patch.object(install, "ERPNEXT_DEFAULT_UOM", OLD),
			patch.object(install, "TENANT_DEFAULT_UOM", NEW),
		):
			rename_default_uom_or_log()
		self.assert_renamed()

	def test_a_failure_is_logged_and_leaves_the_unit(self):
		with (
			patch.object(install, "ERPNEXT_DEFAULT_UOM", OLD),
			patch.object(install, "TENANT_DEFAULT_UOM", NEW),
			patch.object(install, "rename_doc", side_effect=frappe.ValidationError),
		):
			rename_default_uom_or_log()
		self.assertTrue(frappe.db.exists("UOM", OLD))
		self.assertEqual(frappe.db.get_value("Item", self.item, "stock_uom"), OLD)
		self.assertTrue(frappe.db.exists("Error Log", {"method": ("like", f"%{OLD}%")}))
