"""« Commande client » in the Stock menu, above « Bon de livraison » (CHW-109).

The Magasinier starts a delivery from the client's order and reads orders, but has no Selling menu.
A menu entry cannot name a role: everyone with the Stock menu who reads orders sees it.

Added by code, not a fixture: Frappe keeps one arrangement of the Stock menu for the whole site, under
a random name. A fixture would stop the migrate on a site that already has its own (« already
exists »), and would undo at each migrate what an administrator changes in the menu. Runs at install
and once through a patch, so an entry hidden or removed later stays so.
"""

import frappe

MODULE = "Stock"
ORDER = ("DocType", "Sales Order")
DELIVERY_NOTE = ("DocType", "Delivery Note")

# ERPNext's Stock menu down to the delivery note. Naming the entries places the order among them (an
# entry alone goes last); the ones not named keep their order below, and labels stay ERPNext's.
ENTRIES_ABOVE = (
	("Workspace", "Stock"),
	("Dashboard", "Stock"),
	("DocType", "Item"),
	("DocType", "Warehouse"),
	("DocType", "Material Request"),
	("DocType", "Stock Entry"),
	("DocType", "Stock Reconciliation"),
	("DocType", "Purchase Receipt"),
)


def add_orders_to_stock_menu() -> None:
	if not frappe.db.exists("DocType", "Custom Sidebar"):
		return
	name = frappe.db.get_value("Custom Sidebar", {"module": MODULE, "user": ("is", "not set")})
	if name:
		menu = frappe.get_doc("Custom Sidebar", name)
		rows = list(menu.sidebar_items)
	else:
		menu = frappe.new_doc("Custom Sidebar", module=MODULE, user="")
		rows = [_entry(link) for link in (*ENTRIES_ABOVE, DELIVERY_NOTE)]

	links = [(row.get("link_type"), row.get("link_to")) for row in rows]
	if ORDER in links:
		return
	order = _entry(ORDER, label="Sales Order", icon="shopping-cart", collapsible=1, added=1)
	rows.insert(links.index(DELIVERY_NOTE) if DELIVERY_NOTE in links else len(rows), order)

	menu.set("sidebar_items", [])
	for idx, row in enumerate(rows, 1):
		menu.append("sidebar_items", row).idx = idx
	menu.save(ignore_permissions=True)


def _entry(link: tuple[str, str], **values) -> dict:
	return {"type": "Link", "link_type": link[0], "link_to": link[1], **values}
