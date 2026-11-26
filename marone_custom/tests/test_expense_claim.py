"""Tenant expense types (CHW-379). The claim flow and its checks are tested in morocco_localization."""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from marone_custom.install import (
	EXPENSE_CLAIM_TYPES,
	HRMS_DEFAULT_EXPENSE_CLAIM_TYPES,
	create_expense_claim_types,
	remove_unused_hrms_default_types,
	setup_expense_claim_types,
)


class TestExpenseClaimTypes(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()
		super().tearDown()

	def test_french_types_exist(self):
		for expense_type in EXPENSE_CLAIM_TYPES:
			self.assertTrue(frappe.db.exists("Expense Claim Type", expense_type), expense_type)

	def test_missing_type_is_created_and_accounts_are_not_set(self):
		frappe.delete_doc("Expense Claim Type", "Divers", ignore_permissions=True, force=True)
		create_expense_claim_types()
		self.assertTrue(frappe.db.exists("Expense Claim Type", "Divers"))
		# The accountant chooses the account of each type; nothing maps it to a default here.
		self.assertFalse(frappe.db.exists("Expense Claim Account", {"parent": "Divers"}))

	def test_existing_type_is_left_as_it_is(self):
		frappe.db.set_value("Expense Claim Type", "Repas", "description", "_Test EC description")
		create_expense_claim_types()
		self.assertEqual(
			frappe.db.get_value("Expense Claim Type", "Repas", "description"), "_Test EC description"
		)

	def test_unused_hrms_defaults_are_removed(self):
		for expense_type in HRMS_DEFAULT_EXPENSE_CLAIM_TYPES:
			if not frappe.db.exists("Expense Claim Type", expense_type):
				frappe.get_doc({"doctype": "Expense Claim Type", "expense_type": expense_type}).insert()
		setup_expense_claim_types()
		for expense_type in HRMS_DEFAULT_EXPENSE_CLAIM_TYPES:
			self.assertFalse(frappe.db.exists("Expense Claim Type", expense_type), expense_type)

	def test_hrms_default_in_use_is_kept(self):
		if not frappe.db.exists("Expense Claim Type", "Travel"):
			frappe.get_doc({"doctype": "Expense Claim Type", "expense_type": "Travel"}).insert()
		real_exists = frappe.db.exists

		def travel_is_used(doctype, filters=None, *args, **kwargs):
			if doctype == "Expense Claim Detail" and filters == {"expense_type": "Travel"}:
				return True
			return real_exists(doctype, filters, *args, **kwargs)

		with patch.object(frappe.db, "exists", side_effect=travel_is_used):
			remove_unused_hrms_default_types()
		self.assertTrue(frappe.db.exists("Expense Claim Type", "Travel"))
