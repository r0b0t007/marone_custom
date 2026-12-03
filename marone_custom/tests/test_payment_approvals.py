"""Credit-limit role and cheque account (CHW-110)."""

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.install import (
	CHEQUE_ACCOUNT_NAME,
	CHEQUE_MODE_OF_PAYMENT,
	CREDIT_CONTROLLER_ROLE,
	setup_cheque_account,
	setup_payment_approvals,
)


class TestPaymentApprovals(IntegrationTestCase):
	def setUp(self):
		self.company = frappe.get_all("Company", pluck="name", limit=1)[0]
		if not frappe.db.exists("Role", CREDIT_CONTROLLER_ROLE):
			frappe.get_doc({"doctype": "Role", "role_name": CREDIT_CONTROLLER_ROLE}).insert(
				ignore_permissions=True
			)

	def tearDown(self):
		frappe.db.rollback()
		super().tearDown()

	def remove_cheque_setup(self):
		mode = frappe.get_doc("Mode of Payment", CHEQUE_MODE_OF_PAYMENT)
		mode.set("accounts", [row for row in mode.accounts if row.company != self.company])
		mode.save(ignore_permissions=True)
		for name in frappe.get_all(
			"Account", {"company": self.company, "account_name": CHEQUE_ACCOUNT_NAME}, pluck="name"
		):
			frappe.delete_doc("Account", name, ignore_permissions=True, force=True)

	def test_credit_controller_set_when_empty(self):
		frappe.db.set_single_value("Accounts Settings", "credit_controller", None)
		setup_payment_approvals()
		self.assertEqual(
			frappe.db.get_single_value("Accounts Settings", "credit_controller"), CREDIT_CONTROLLER_ROLE
		)

	def test_credit_controller_kept_when_chosen(self):
		frappe.db.set_single_value("Accounts Settings", "credit_controller", "System Manager")
		setup_payment_approvals()
		self.assertEqual(
			frappe.db.get_single_value("Accounts Settings", "credit_controller"), "System Manager"
		)

	def test_cheque_account_created_next_to_cash_and_set_on_mode(self):
		self.remove_cheque_setup()
		account = setup_cheque_account(self.company)
		cash = frappe.db.get_value("Company", self.company, "default_cash_account")
		self.assertEqual(
			frappe.db.get_value("Account", account, "parent_account"),
			frappe.db.get_value("Account", cash, "parent_account"),
		)
		self.assertEqual(frappe.db.get_value("Account", account, "account_type"), "Bank")
		mode = frappe.get_doc("Mode of Payment", CHEQUE_MODE_OF_PAYMENT)
		self.assertEqual([r.default_account for r in mode.accounts if r.company == self.company], [account])

	def test_running_again_changes_nothing(self):
		self.remove_cheque_setup()
		first = setup_cheque_account(self.company)
		second = setup_cheque_account(self.company)
		self.assertEqual(first, second)
		self.assertEqual(
			frappe.db.count("Account", {"company": self.company, "account_name": CHEQUE_ACCOUNT_NAME}), 1
		)
		mode = frappe.get_doc("Mode of Payment", CHEQUE_MODE_OF_PAYMENT)
		self.assertEqual(len([r for r in mode.accounts if r.company == self.company]), 1)

	def test_account_chosen_by_the_accountant_is_kept(self):
		self.remove_cheque_setup()
		cash = frappe.db.get_value("Company", self.company, "default_cash_account")
		mode = frappe.get_doc("Mode of Payment", CHEQUE_MODE_OF_PAYMENT)
		mode.append("accounts", {"company": self.company, "default_account": cash})
		mode.save(ignore_permissions=True)
		setup_cheque_account(self.company)
		mode.reload()
		self.assertEqual([r.default_account for r in mode.accounts if r.company == self.company], [cash])

	def test_company_without_chart_is_skipped(self):
		frappe.db.set_value("Company", self.company, "default_cash_account", None)
		self.remove_cheque_setup()
		self.assertIsNone(setup_cheque_account(self.company))
