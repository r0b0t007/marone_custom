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
	item_group = frappe.db.get_value("Item Group", {"is_group": 0}, "name")
	_get_or_insert(
		"Item",
		ITEM,
		{
			"item_code": ITEM,
			"item_name": ITEM,
			"item_group": item_group,
			"stock_uom": frappe.db.get_value("UOM", {"enabled": 1}, "name"),
			"is_stock_item": 1,
		},
	)
	_get_or_insert(
		"Customer",
		CUSTOMER,
		{
			"customer_name": CUSTOMER,
			"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}, "name"),
			"territory": frappe.db.get_value("Territory", {"is_group": 0}, "name"),
		},
	)
	_get_or_insert(
		"Supplier",
		SUPPLIER,
		{
			"supplier_name": SUPPLIER,
			"supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0}, "name"),
		},
	)
	return warehouse


class TestTenantRoleMatrix(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		apply_matrices(load_matrices(), commit=False)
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
