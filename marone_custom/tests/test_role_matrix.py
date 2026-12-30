"""The tenant role matrix, tried as real users (CHW-110).

Everything here is fictional and rolled back after each test: the site may hold real records, so the
tests create their own company, warehouse, customer, supplier and item; they only link them to
existing groups, territories and units, and never read or change other records.
The matrix is applied inside the test's transaction, the way after_migrate applies it.
"""

from unittest.mock import patch

import frappe
from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note
from fake_company_brand.role_matrix import apply_matrices, load_matrices
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, flt, getdate, nowdate

COMPANY = "_Test RM Société"
ABBR = "_TRMS"
ITEM = "_Test RM Article"
ITEM_2 = "_Test RM Article 2"
SELLING = "_Test RM Vente"
CUSTOMER = "_Test RM Client"
SUPPLIER = "_Test RM Fournisseur"
COST_LEVEL = 5
PRICE_LEVEL = 6


def _uncached_meta():
	"""Read metadata from the database, not the shared cache: other processes of the bench (workers,
	web) can cache the committed meta again between this transaction's changes and the reads."""
	get_meta = frappe.get_meta
	return patch("frappe.get_meta", lambda doctype, cached=True: get_meta(doctype, cached=False))


def _user(email, *roles):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "Test RM",
				"send_welcome_email": 0,
				"roles": [{"role": r} for r in roles],
			}
		).insert(ignore_permissions=True)
	frappe.clear_cache(user=email)
	return email


def _get_or_insert(doctype, name, values, key="name"):
	if frappe.db.exists(doctype, name):
		return name
	return frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True).name


def _account(name, parent_root_type, account_type=None):
	company_account = f"{name} - {ABBR}"
	if frappe.db.exists("Account", company_account):
		return company_account
	parent = frappe.db.get_value(
		"Account", {"company": COMPANY, "is_group": 1, "root_type": parent_root_type}, order_by="lft desc"
	)
	return (
		frappe.get_doc(
			{
				"doctype": "Account",
				"account_name": name,
				"company": COMPANY,
				"parent_account": parent,
				"account_type": account_type,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def _tree_leaf(doctype, root, leaf):
	"""A leaf of a tree DocType (Item Group, Customer Group...) under its root, both created when
	missing: a CI site has no setup wizard, so ERPNext's default trees are empty."""
	name_field = frappe.scrub(doctype) + "_name"
	parent_field = "parent_" + frappe.scrub(doctype)
	if not frappe.db.exists(doctype, root):
		frappe.get_doc({"doctype": doctype, name_field: root, "is_group": 1}).insert(ignore_permissions=True)
	return _get_or_insert(doctype, leaf, {name_field: leaf, parent_field: root})


def _master_data():
	today = getdate(nowdate())
	for party_type, account_type in (("Customer", "Receivable"), ("Supplier", "Payable")):
		_get_or_insert("Party Type", party_type, {"party_type": party_type, "account_type": account_type})
	if not frappe.db.exists(
		"Fiscal Year", {"year_start_date": ("<=", today), "year_end_date": (">=", today)}
	):
		frappe.get_doc(
			{
				"doctype": "Fiscal Year",
				"year": f"_Test RM {today.year}",
				"year_start_date": f"{today.year}-01-01",
				"year_end_date": f"{today.year}-12-31",
			}
		).insert(ignore_permissions=True)
	# A new company makes its warehouses; ERPNext's setup wizard creates this type, a CI site has none.
	_get_or_insert("Warehouse Type", "Transit", {"name": "Transit"})
	_get_or_insert(
		"Company",
		COMPANY,
		{
			"company_name": COMPANY,
			"abbr": ABBR,
			"default_currency": "MAD",
			"country": "Morocco",
			"enable_perpetual_inventory": 0,
		},
	)
	warehouse = frappe.db.get_value("Warehouse", {"company": COMPANY, "is_group": 0}, "name")
	# Own groups and unit: a CI site has no setup wizard, so none of ERPNext's defaults exist.
	for entry_type in ("Material Receipt", "Material Transfer"):
		_get_or_insert("Stock Entry Type", entry_type, {"name": entry_type, "purpose": entry_type})
	item_group = _tree_leaf("Item Group", "All Item Groups", "_Test RM Groupe")
	uom = _get_or_insert("UOM", "_Test RM Unité", {"uom_name": "_Test RM Unité"})
	for item_code in (ITEM, ITEM_2):
		_get_or_insert(
			"Item",
			item_code,
			{
				"item_code": item_code,
				"item_name": item_code,
				"item_group": item_group,
				"stock_uom": uom,
				"is_stock_item": 1,
			},
		)
	_get_or_insert(
		"Price List",
		SELLING,
		{"price_list_name": SELLING, "enabled": 1, "selling": 1, "currency": "MAD"},
	)
	for item_code, rate in ((ITEM, 100), (ITEM_2, 70)):
		if not frappe.db.exists("Item Price", {"item_code": item_code, "price_list": SELLING}):
			frappe.get_doc(
				{
					"doctype": "Item Price",
					"item_code": item_code,
					"price_list": SELLING,
					"price_list_rate": rate,
				}
			).insert(ignore_permissions=True)
	_get_or_insert(
		"Customer",
		CUSTOMER,
		{
			"customer_name": CUSTOMER,
			"customer_group": _tree_leaf("Customer Group", "All Customer Groups", "_Test RM Clients"),
			"territory": _tree_leaf("Territory", "All Territories", "_Test RM Territoire"),
		},
	)
	_get_or_insert(
		"Supplier",
		SUPPLIER,
		{
			"supplier_name": SUPPLIER,
			"supplier_group": _tree_leaf("Supplier Group", "All Supplier Groups", "_Test RM Fournisseurs"),
		},
	)
	return warehouse


class TestTenantRoleMatrix(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		apply_matrices(load_matrices())
		self.warehouse = _master_data()
		self.magasinier = _user("_test_rm_magasinier@example.com", "Magasinier")
		self.direction = _user("_test_rm_direction@example.com", "Direction")
		self.gestionnaire = _user("_test_rm_gestionnaire@example.com", "Gestionnaire")
		self.proprietaire = _user("_test_rm_proprietaire@example.com", "Propriétaire")

	def _read_meta_from_db(self):
		meta = _uncached_meta()
		meta.start()
		self.addCleanup(meta.stop)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()
		frappe.clear_cache()
		super().tearDown()

	def _receive(self, item_code, qty, rate, warehouse=None):
		se = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Receipt",
				"company": COMPANY,
				"items": [
					{
						"item_code": item_code,
						"t_warehouse": warehouse or self.warehouse,
						"qty": qty,
						"basic_rate": rate,
					}
				],
			}
		).insert()
		se.submit()

	def _purchase_order(self):
		po = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"company": COMPANY,
				"supplier": SUPPLIER,
				"currency": "MAD",
				"transaction_date": nowdate(),
				"schedule_date": add_days(nowdate(), 3),
				"set_warehouse": self.warehouse,
				"items": [
					{"item_code": ITEM, "warehouse": self.warehouse, "qty": 10, "rate": 50},
					{"item_code": ITEM_2, "warehouse": self.warehouse, "qty": 5, "rate": 80},
				],
			}
		).insert()
		po.submit()
		return po

	def _sales_order(self):
		so = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"company": COMPANY,
				"customer": CUSTOMER,
				"currency": "MAD",
				"transaction_date": nowdate(),
				"delivery_date": add_days(nowdate(), 3),
				"items": [{"item_code": ITEM, "warehouse": self.warehouse, "qty": 2, "rate": 100}],
				"taxes": [
					{
						"charge_type": "On Net Total",
						"account_head": _account("_Test RM TVA facturée", "Liability", "Tax"),
						"description": "TVA 20 %",
						"rate": 20,
					}
				],
				"apply_discount_on": "Grand Total",
				"discount_amount": 12,
			}
		).insert()
		so.submit()
		return so

	def test_magasinier_delivery_note_from_order_keeps_taxes_and_discount(self):
		so = self._sales_order()
		self.assertEqual(flt(so.grand_total), 228)  # 200 + 40 TVA - 12

		frappe.set_user(self.magasinier)
		dn = make_delivery_note(so.name)
		dn.insert()
		frappe.set_user("Administrator")

		dn.reload()
		self.assertEqual(len(dn.taxes), 1, "the taxes table is kept")
		self.assertEqual(flt(dn.taxes[0].tax_amount), flt(so.taxes[0].tax_amount))
		self.assertEqual(flt(dn.discount_amount), 12, "the fixed header discount is kept")
		self.assertEqual(dn.apply_discount_on, "Grand Total")
		self.assertEqual(flt(dn.items[0].rate), 100)
		self.assertEqual(flt(dn.grand_total), flt(so.grand_total))

		# the Magasinier does not read selling prices or costs; the Gestionnaire reads prices
		self._read_meta_from_db()
		for user, sees_prices in ((self.magasinier, False), (self.gestionnaire, True)):
			levels = frappe.get_meta("Delivery Note").get_permlevel_access("read", user=user)
			self.assertEqual(PRICE_LEVEL in levels, sees_prices, user)
			self.assertNotIn(COST_LEVEL, levels, user)
			item_fields = frappe.get_meta("Delivery Note Item").get_permitted_fieldnames(
				parenttype="Delivery Note", user=user
			)
			tax_fields = frappe.get_meta("Sales Taxes and Charges").get_permitted_fieldnames(
				parenttype="Delivery Note", user=user
			)
			self.assertEqual("rate" in item_fields, sees_prices, user)
			self.assertEqual("tax_amount" in tax_fields, sees_prices, user)
			self.assertNotIn("incoming_rate", item_fields, user)
			self.assertIn("qty", item_fields, user)
			grand_total = frappe.get_meta("Delivery Note").get_permitted_fieldnames(user=user)
			self.assertEqual("grand_total" in grand_total, sees_prices, user)

		# tax amounts stay readable on the invoice for the roles that read invoices
		self.assertIn(
			PRICE_LEVEL, frappe.get_meta("Sales Invoice").get_permlevel_access("read", user=self.gestionnaire)
		)

	def test_direction_purchase_receipt_keeps_valuation_charge(self):
		po = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"company": COMPANY,
				"supplier": SUPPLIER,
				"currency": "MAD",
				"transaction_date": nowdate(),
				"schedule_date": add_days(nowdate(), 3),
				"set_warehouse": self.warehouse,
				"items": [{"item_code": ITEM, "warehouse": self.warehouse, "qty": 10, "rate": 50}],
				"taxes": [
					{
						"category": "Valuation",
						"add_deduct_tax": "Add",
						"charge_type": "Actual",
						"account_head": _account("_Test RM Fret", "Expense"),
						"description": "Fret",
						"tax_amount": 100,
					}
				],
				"apply_discount_on": "Net Total",
				"discount_amount": 50,
			}
		).insert()
		po.submit()

		# neither reads purchase orders: the receipt is mapped for them, then saved by them
		for user in (self.direction, self.magasinier):
			pr = make_purchase_receipt(po.name)
			frappe.set_user(user)
			pr.insert()
			frappe.set_user("Administrator")

			pr.reload()
			self.assertEqual(len(pr.taxes), 1, f"{user}: the valuation charge is kept")
			self.assertEqual(flt(pr.taxes[0].tax_amount), 100)
			self.assertEqual(flt(pr.discount_amount), 50, f"{user}: the header discount is kept")
			# (500 - 50 discount) / 10 + 100 / 10
			self.assertEqual(flt(pr.items[0].valuation_rate), 55, user)

		self._read_meta_from_db()
		for user, sees_costs in ((self.direction, False), (self.proprietaire, True)):
			self.assertEqual(
				COST_LEVEL in frappe.get_meta("Purchase Receipt").get_permlevel_access("read", user=user),
				sees_costs,
				user,
			)
			for child, field in (
				("Purchase Receipt Item", "rate"),
				("Purchase Receipt Item", "valuation_rate"),
				("Purchase Taxes and Charges", "tax_amount"),
			):
				permitted = frappe.get_meta(child).get_permitted_fieldnames(
					parenttype="Purchase Receipt", user=user
				)
				self.assertEqual(field in permitted, sees_costs, f"{user} {child}.{field}")

	def test_saved_receipt_drafts_take_rates_from_the_order(self):
		po = self._purchase_order()
		pr = make_purchase_receipt(po.name)
		second = pr.items.pop(1).as_dict()
		frappe.set_user(self.direction)
		pr.insert()
		# a row added to the saved draft: its rate comes from its order line, not 0
		pr = frappe.get_doc("Purchase Receipt", pr.name)
		pr.append(
			"items",
			{
				k: second[k]
				for k in (
					"item_code",
					"qty",
					"uom",
					"stock_uom",
					"conversion_factor",
					"warehouse",
					"purchase_order",
					"purchase_order_item",
				)
			},
		)
		pr.items[1].rate = 0
		pr.save()
		frappe.set_user("Administrator")
		pr.reload()
		self.assertEqual([flt(row.rate) for row in pr.items], [50, 80])

		# what changes the stock value without showing it is refused: another unit than the order's,
		# a valuation charge or a header discount that the order does not have
		for change in ("unit", "charge", "discount"):
			frappe.set_user("Administrator")
			pr = make_purchase_receipt(po.name)  # mapped for the Direction, which cannot read orders
			frappe.set_user(self.direction)
			if change == "unit":
				pr.items[0].conversion_factor = 12
			elif change == "charge":
				pr.append(
					"taxes",
					{
						"category": "Valuation",
						"add_deduct_tax": "Add",
						"charge_type": "On Net Total",
						"account_head": _account("_Test RM Fret", "Expense"),
						"description": "Fret",
						"rate": 30,
					},
				)
			else:
				pr.additional_discount_percentage = 10
			with self.assertRaises(frappe.PermissionError, msg=change):
				pr.insert()
		frappe.set_user("Administrator")

		# without its order line, the Direction cannot submit a receipt (it cannot see the price)
		frappe.set_user(self.direction)
		free = frappe.get_doc(
			{
				"doctype": "Purchase Receipt",
				"company": COMPANY,
				"supplier": SUPPLIER,
				"currency": "MAD",
				"posting_date": nowdate(),
				"set_warehouse": self.warehouse,
				"items": [{"item_code": ITEM, "warehouse": self.warehouse, "qty": 3, "rate": 40}],
			}
		).insert()
		with self.assertRaises(frappe.PermissionError):
			free.submit()
		frappe.set_user("Administrator")

	def test_saved_stock_drafts_fetch_hidden_amounts_again(self):
		other = next(
			name
			for name, kind in frappe.get_all(
				"Warehouse",
				filters={"company": COMPANY, "is_group": 0, "name": ("!=", self.warehouse)},
				fields=["name", "warehouse_type"],
				as_list=True,
			)
			if kind != "Transit"
		)
		self._receive(ITEM, 10, 50)
		self._receive(ITEM_2, 10, 80)

		# a delivery note row added by the Magasinier: price list price, not 0
		dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"company": COMPANY,
				"customer": CUSTOMER,
				"currency": "MAD",
				"selling_price_list": SELLING,
				"posting_date": nowdate(),
				"items": [{"item_code": ITEM, "warehouse": self.warehouse, "qty": 1}],
			}
		).insert()
		self.assertEqual(flt(dn.items[0].rate), 100)
		frappe.set_user(self.magasinier)
		dn = frappe.get_doc("Delivery Note", dn.name)
		dn.append("items", {"item_code": ITEM_2, "warehouse": self.warehouse, "qty": 2, "rate": 0})
		dn.save()
		frappe.set_user("Administrator")
		dn.reload()
		self.assertEqual([flt(row.rate) for row in dn.items], [100, 70])

		# a row moved to another warehouse keeps its negotiated price (60, list price 70)
		dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"company": COMPANY,
				"customer": CUSTOMER,
				"currency": "MAD",
				"selling_price_list": SELLING,
				"posting_date": nowdate(),
				"items": [{"item_code": ITEM_2, "warehouse": self.warehouse, "qty": 1, "rate": 60}],
			}
		).insert()
		frappe.set_user(self.magasinier)
		dn = frappe.get_doc("Delivery Note", dn.name)
		dn.items[0].warehouse = other
		dn.save()
		frappe.set_user("Administrator")
		dn.reload()
		self.assertEqual(flt(dn.items[0].rate), 60)

		# a stock count line with no stock history is an opening: the owner's, refused here
		frappe.set_user(self.magasinier)
		opening = frappe.get_doc(
			{
				"doctype": "Stock Reconciliation",
				"company": COMPANY,
				"purpose": "Stock Reconciliation",
				"posting_date": nowdate(),
				"items": [{"item_code": ITEM_2, "warehouse": other, "qty": 5, "valuation_rate": 960}],
			}
		)
		with self.assertRaises(frappe.PermissionError):
			opening.insert()
		frappe.set_user("Administrator")

		# a transfer row whose item changes: the new item's valuation, not the old one's
		frappe.set_user(self.magasinier)
		se = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Transfer",
				"company": COMPANY,
				"items": [{"item_code": ITEM, "s_warehouse": self.warehouse, "t_warehouse": other, "qty": 2}],
			}
		).insert()
		se = frappe.get_doc("Stock Entry", se.name)
		se.items[0].item_code = ITEM_2
		se.save()
		frappe.set_user("Administrator")
		se.reload()
		self.assertEqual(flt(se.items[0].basic_rate), 80)

		# a stock count saved at one valuation and submitted later: no revaluation by the Direction
		frappe.set_user(self.magasinier)
		count = frappe.get_doc(
			{
				"doctype": "Stock Reconciliation",
				"company": COMPANY,
				"purpose": "Stock Reconciliation",
				"posting_date": nowdate(),
				"set_posting_time": 1,
				"posting_time": "23:59:00",
				"items": [{"item_code": ITEM, "warehouse": self.warehouse, "qty": 12, "valuation_rate": 30}],
			}
		).insert()
		frappe.set_user("Administrator")
		self._receive(ITEM, 10, 60)  # the average moves to 55
		frappe.set_user(self.direction)
		count = frappe.get_doc("Stock Reconciliation", count.name)
		count.submit()
		frappe.set_user("Administrator")
		count.reload()
		self.assertEqual(flt(count.items[0].valuation_rate), 55)

	def test_direction_and_owner_import_items(self):
		"""CHW-113: Direction and Propriétaire import items through Data Import."""
		for user in (self.direction, self.proprietaire):
			with self.subTest(user=user):
				self.assertTrue(frappe.has_permission("Item", "import", user=user))
				self.assertTrue(frappe.has_permission("Data Import", "create", user=user))
		self.assertFalse(frappe.has_permission("Item", "import", user=self.magasinier))
		self.assertFalse(frappe.has_permission("Data Import", "create", user=self.magasinier))

		frappe.set_user(self.direction)
		data_import = frappe.get_doc(
			{"doctype": "Data Import", "reference_doctype": "Item", "import_type": "Insert New Records"}
		).insert()
		frappe.set_user("Administrator")
		self.assertEqual(data_import.reference_doctype, "Item")

	def test_the_commercial_picks_the_sales_setup_without_opening_it(self):
		"""Owner, 2026-12-19: customer groups, territories and sales persons are picked on a client or a
		quote but leave the Commercial's menu, which lists what a user can read."""
		commercial = _user("_test_rm_commercial@example.com", "Commercial")
		for doctype in ("Customer Group", "Territory", "Sales Person"):
			with self.subTest(doctype=doctype):
				self.assertTrue(frappe.has_permission(doctype, "select", user=commercial))
				self.assertFalse(frappe.has_permission(doctype, "read", user=commercial))
				self.assertTrue(frappe.has_permission(doctype, "read", user=self.direction))

		from frappe.boot import get_module_sidebars
		from frappe.desk.search import search_widget

		group = _tree_leaf("Customer Group", "All Customer Groups", "_Test RM Groupe")
		territory = _tree_leaf("Territory", "All Territories", "_Test RM Région")
		frappe.set_user(commercial)
		try:
			# picked in a link field
			self.assertIn(territory, str(search_widget("Territory", txt="_Test RM", filters={"is_group": 0})))
			customer = frappe.get_doc(
				{
					"doctype": "Customer",
					"customer_name": "_Test RM Client Configuration",
					"customer_group": group,
					"territory": territory,
				}
			).insert()
			self.assertEqual((customer.customer_group, customer.territory), (group, territory))
			# and gone from the Ventes menu
			selling = get_module_sidebars().get("Selling")
			self.assertTrue(selling)
			links = {item.get("link_to") for item in selling["items"]}
			self.assertTrue({"Quotation", "Customer"} <= links)
			self.assertFalse(links & {"Customer Group", "Territory", "Sales Person"})
		finally:
			frappe.set_user("Administrator")

	def test_statements_and_collections_for_the_sales_managers(self):
		"""Owner, 2026-12-20: the Direction and the Gestionnaire print client statements and read the
		monthly collections, without opening the ledger."""
		for user in (self.direction, self.gestionnaire):
			with self.subTest(user=user):
				# the ageing under the balance lists the Journal Entries with the user's permissions
				for doctype in ("GL Entry", "Journal Entry"):
					self.assertTrue(frappe.has_permission(doctype, "select", user=user))
					self.assertFalse(frappe.has_permission(doctype, "read", user=user))
		report = frappe.get_doc("Report", "Customer Collection By Month")
		for user in (self.direction, self.gestionnaire, self.proprietaire):
			with self.subTest(user=user):
				frappe.set_user(user)
				try:
					self.assertTrue(report.is_permitted())
				finally:
					frappe.set_user("Administrator")

	def test_client_prices_by_direction_and_gestionnaire(self):
		"""CHW-387: the Direction and the Gestionnaire set client prices, with an end date at most 12
		months away; below the standard price only the Direction does; standard prices stay with the
		owner; the Commercial has no rights on prices."""

		def price(user, valid_from, rate=80, customer=CUSTOMER, valid_upto=None):
			frappe.set_user(user)
			try:
				return frappe.get_doc(
					{
						"doctype": "Item Price",
						"item_code": ITEM,
						"price_list": SELLING,
						"price_list_rate": rate,
						"customer": customer,
						"valid_from": valid_from,
						"valid_upto": valid_upto,
					}
				).insert()
			finally:
				frappe.set_user("Administrator")

		today = nowdate()
		for offset, user in enumerate((self.direction, self.gestionnaire)):
			start = add_days(today, offset * 10)
			with self.subTest(user=user):
				with self.assertRaisesRegex(frappe.ValidationError, "date de fin"):
					price(user, start)
				with self.assertRaisesRegex(frappe.ValidationError, "12 mois"):
					price(user, start, rate=100, valid_upto=add_days(start, 400))
				with self.assertRaises(frappe.PermissionError):
					price(user, add_days(today, 30), customer=None)
		# at the standard price (100) both may; under it only the Direction, which approves sales
		self.assertTrue(price(self.direction, today, valid_upto=add_days(today, 5)).name)
		with self.assertRaisesRegex(frappe.PermissionError, "Direction"):
			price(self.gestionnaire, add_days(today, 10), valid_upto=add_days(today, 15))
		self.assertTrue(
			price(self.gestionnaire, add_days(today, 10), rate=100, valid_upto=add_days(today, 15)).name
		)
		self.assertTrue(price(self.proprietaire, add_days(today, 30), customer=None).name)
		commercial = _user("_test_rm_commercial@example.com", "Commercial")
		self.assertFalse(frappe.has_permission("Item Price", "create", user=commercial))

	def test_quotes_by_the_owner_and_for_prospects(self):
		"""The owner creates and submits quotes, at the 20 % TVA only the Direction changes; below the
		reference price the Direction still submits. The sales profiles quote prospects, and the order made from
		a prospect's quote makes the client."""
		from erpnext.selling.doctype.quotation.quotation import make_sales_order

		def quote(user, quotation_to, party_name, rate=100, **values):
			frappe.set_user(user)
			try:
				return frappe.get_doc(
					{
						"doctype": "Quotation",
						"company": COMPANY,
						"quotation_to": quotation_to,
						"party_name": party_name,
						"currency": "MAD",
						"selling_price_list": SELLING,
						"transaction_date": nowdate(),
						"items": [{"item_code": ITEM, "qty": 1, "rate": rate}],
						**values,
					}
				).insert()
			finally:
				frappe.set_user("Administrator")

		def as_user(user, action):
			frappe.set_user(user)
			try:
				return action()
			finally:
				frappe.set_user("Administrator")

		# below the list price (100), whichever list is the reference: the Direction must approve
		below = quote(self.proprietaire, "Customer", CUSTOMER, rate=80)
		with self.assertRaisesRegex(frappe.ValidationError, "Direction"):
			as_user(self.proprietaire, below.submit)

		with self.change_settings(
			"Trade Import Settings",
			role_vente_sous_prix_liste=None,
			tva_ventes_par_defaut=1,
			role_modifier_tva_ventes="Direction",
		):
			# TVA des ventes (trade_import.sales_tax, CHW-395): transport is an item line, not a
			# fixed charge, and only the Direction changes the 20 % TVA
			transport = _account("_Test RM Transport facturé", "Income")
			with self.assertRaisesRegex(frappe.ValidationError, "frais fixes"):
				quote(
					self.proprietaire,
					"Customer",
					CUSTOMER,
					taxes=[
						{
							"charge_type": "Actual",
							"account_head": transport,
							"description": "Transport",
							"tax_amount": 100,
						}
					],
				)
			owner_quote = quote(self.proprietaire, "Customer", CUSTOMER)
			row = owner_quote.taxes[0]
			self.assertEqual((len(owner_quote.taxes), flt(row.rate)), (1, 20))
			self.assertEqual(flt(row.tax_amount, owner_quote.precision("tax_amount", row)), 20)
			owner_quote.taxes[0].rate = 10
			with self.assertRaisesRegex(frappe.ValidationError, "Direction"):
				as_user(self.proprietaire, owner_quote.save)
			owner_quote.reload()
			as_user(self.proprietaire, owner_quote.submit)
			self.assertEqual(owner_quote.docstatus, 1)

			commercial = _user("_test_rm_commercial@example.com", "Commercial")
			for user in (commercial, self.gestionnaire, self.direction, self.proprietaire):
				self.assertTrue(frappe.has_permission("Prospect", "create", user=user), user)
			self.assertFalse(frappe.has_permission("Prospect", "read", user=self.magasinier))
			prospect = as_user(
				commercial,
				frappe.get_doc(
					{"doctype": "Prospect", "company_name": "_Test RM Prospect", "company": COMPANY}
				).insert,
			)
			prospect_quote = quote(commercial, "Prospect", prospect.name)
			as_user(commercial, prospect_quote.submit)

			def order_for_the_prospect():
				order = make_sales_order(prospect_quote.name)
				order.delivery_date = add_days(nowdate(), 3)
				for row in order.items:
					row.warehouse = self.warehouse
				return order.insert()

			order = as_user(commercial, order_for_the_prospect)
			self.assertEqual(frappe.db.get_value("Customer", order.customer, "prospect_name"), prospect.name)

	def test_buying_prices_and_the_standard_price_column_stay_hidden(self):
		"""CHW-387: Item Price rights do not open buying prices; « Prix standard » is a selling price,
		hidden where the matrix hides them (orders and delivery notes)."""
		self._read_meta_from_db()
		buying = "_Test RM Achat"
		_get_or_insert(
			"Price List",
			buying,
			{"price_list_name": buying, "enabled": 1, "buying": 1, "selling": 0, "currency": "MAD"},
		)
		price = frappe.get_doc(
			{"doctype": "Item Price", "item_code": ITEM, "price_list": buying, "price_list_rate": 40}
		).insert(ignore_permissions=True)
		for user in (self.direction, self.gestionnaire):
			with self.subTest(user=user):
				self.assertFalse(frappe.has_permission("Item Price", "read", doc=price, user=user))
		self.assertTrue(frappe.has_permission("Item Price", "read", doc=price, user=self.proprietaire))
		for doctype in ("Sales Order Item", "Delivery Note Item"):
			self.assertEqual(frappe.get_meta(doctype).get_field("prix_standard").permlevel, PRICE_LEVEL)

	def test_stock_values_and_reports(self):
		self._read_meta_from_db()
		for doctype, field in (
			("Bin", "valuation_rate"),
			("Bin", "stock_value"),
			("Stock Ledger Entry", "stock_queue"),
			("Stock Ledger Entry", "stock_value_difference"),
			("Item", "valuation_rate"),
			("Stock Entry Detail", "basic_rate"),
			("Landed Cost Taxes and Charges", "amount"),
		):
			self.assertEqual(frappe.get_meta(doctype).get_field(field).permlevel, COST_LEVEL, field)
		# input and table fields are never hidden
		for doctype, field in (
			("Delivery Note", "taxes"),
			("Delivery Note", "discount_amount"),
			("Purchase Receipt", "taxes"),
			("Stock Entry", "additional_costs"),
		):
			self.assertEqual(frappe.get_meta(doctype).get_field(field).permlevel, 0, f"{doctype}.{field}")

		self.assertTrue(frappe.has_permission("Bin", "read", user=self.magasinier))
		self.assertFalse(frappe.has_permission("Bin", "report", user=self.magasinier))
		self.assertFalse(frappe.has_permission("Bin", "export", user=self.magasinier))
		self.assertTrue(frappe.has_permission("Bin", "report", user=self.proprietaire))

		# the owner reads stock counts (and their valuation) without creating them
		self.assertTrue(frappe.has_permission("Stock Reconciliation", "read", user=self.proprietaire))
		self.assertFalse(frappe.has_permission("Stock Reconciliation", "create", user=self.proprietaire))

		# report roles: the report's own roles stay, the matrix roles are added
		roles = frappe.get_all(
			"Has Role",
			{
				"parenttype": "Custom Role",
				"parent": ("in", frappe.get_all("Custom Role", {"report": "General Ledger"}, pluck="name")),
			},
			pluck="role",
		)
		self.assertTrue(
			{"Accounts User", "Accounts Manager", "Auditor", "Comptable", "Propriétaire"} <= set(roles)
		)
		self.assertNotIn("Magasinier", roles)

		# import files come with trade_import's own role, not with matrix rights
		self.assertIn(
			"Responsable Import", [r.role for r in frappe.get_doc("Role Profile", "Propriétaire").roles]
		)
		self.assertFalse(
			frappe.db.exists("Custom DocPerm", {"parent": "Dossier Importation", "role": "Propriétaire"})
		)
		self.assertTrue(frappe.db.get_single_value("Accounts Settings", "credit_controller"))
