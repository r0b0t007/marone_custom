"""« Commande client » in the Stock menu, for the Magasinier (CHW-109)."""

import frappe
from frappe.boot import get_module_sidebars
from frappe.tests import IntegrationTestCase

from marone_custom.stock_menu import add_orders_to_stock_menu
from marone_custom.tests.test_role_matrix import _user

ORDER = ("DocType", "Sales Order")
DELIVERY_NOTE = ("DocType", "Delivery Note")


class TestStockMenu(IntegrationTestCase):
	def setUp(self):
		# whatever the site has: put back by the rollback
		frappe.db.savepoint("stock_menu")
		self.addCleanup(frappe.clear_cache)
		self.addCleanup(frappe.db.rollback, save_point="stock_menu")
		self.addCleanup(frappe.set_user, "Administrator")
		for name in frappe.get_all("Custom Sidebar", {"module": "Stock"}, pluck="name"):
			frappe.delete_doc("Custom Sidebar", name, force=True)

	def _stock_links(self, user):
		frappe.set_user(user)
		links = [(i.get("link_type"), i.get("link_to")) for i in get_module_sidebars()["Stock"]["items"]]
		frappe.set_user("Administrator")
		return links

	def test_the_magasinier_finds_orders_above_delivery_notes(self):
		magasinier = _user("_test_rm_magasinier@example.com", "Magasinier")
		self.assertNotIn(ORDER, self._stock_links(magasinier))
		add_orders_to_stock_menu()
		add_orders_to_stock_menu()
		links = self._stock_links(magasinier)
		self.assertEqual(links.count(ORDER), 1)
		self.assertEqual(links[links.index(ORDER) + 1], DELIVERY_NOTE)
		# the menu still opens on the Stock page, and keeps ERPNext's entries below
		self.assertEqual(links[0], ("Workspace", "Stock"))
		self.assertIn(("Report", "Stock Projected Qty"), links)

	def test_a_user_who_cannot_read_orders_does_not_see_the_entry(self):
		add_orders_to_stock_menu()
		user = _user("_test_menu_item_manager@example.com", "Item Manager")
		self.assertFalse(frappe.has_permission("Sales Order", "read", user=user))
		self.assertNotIn(ORDER, self._stock_links(user))

	def test_an_arrangement_made_by_an_administrator_is_kept(self):
		def row(link_to, **values):
			return {"type": "Link", "link_type": "DocType", "link_to": link_to, **values}

		menu = frappe.new_doc("Custom Sidebar", module="Stock", user="")
		for item in (row("Warehouse", label="Mes dépôts"), row("Item", hidden=1), row("Delivery Note")):
			menu.append("sidebar_items", item)
		menu.insert()

		add_orders_to_stock_menu()
		menu.reload()
		self.assertEqual(
			[(r.link_to, r.label, r.hidden) for r in menu.sidebar_items],
			[
				("Warehouse", "Mes dépôts", 0),
				("Item", None, 1),
				("Sales Order", "Sales Order", 0),
				("Delivery Note", None, 0),
			],
		)

		# hidden later by an administrator: stays hidden
		menu.sidebar_items[2].hidden = 1
		menu.save()
		add_orders_to_stock_menu()
		self.assertEqual(menu.reload().sidebar_items[2].hidden, 1)
