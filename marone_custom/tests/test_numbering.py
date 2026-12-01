from contextlib import contextmanager
from unittest.mock import patch

import frappe
from frappe.model.naming import make_autoname
from frappe.tests import IntegrationTestCase
from frappe.utils import get_datetime
from morocco_localization.numbering import find_rule, give_back_last_rule_number

from marone_custom.numbering import NAMING_RULES, setup_document_numbering

SERIES = {
	"Quotation": "D.YY..MM.-.####",
	"Sales Order": "BC .YY..MM.-.####",
	"Delivery Note": "BL-SANS-REGLE-.####",
	"Sales Invoice": "FA .YY..MM.-.####",
}


@contextmanager
def freeze_time(when):
	"""Set the clock read by Frappe and ERPNext (YY and MM) when they name a document."""
	moment = get_datetime(when)
	with (
		patch("frappe.model.naming.now_datetime", return_value=moment),
		patch("erpnext.accounts.utils.now_datetime", return_value=moment),
	):
		yield


def new_name(doctype, is_return=0, **fields):
	"""Name a new document the way insert does: naming rules first, then the naming series."""
	doc = frappe.new_doc(doctype)
	doc.update({"is_return": is_return, **fields})
	doc.set_new_name()
	return doc.name


def rule_of(prefix):
	return frappe.db.get_value("Document Naming Rule", {"prefix": prefix})


def set_rule_counter(prefix, counter):
	rule = rule_of(prefix)
	frappe.db.set_value("Document Naming Rule", rule, "counter", counter)
	return rule


def clear_rule_cache():
	for doctype in ("Delivery Note", "Sales Invoice"):
		frappe.cache_manager.clear_doctype_map("Document Naming Rule", doctype)


class TestNumbering(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		# Registered before the base class's rollback, so it runs after it: rules created or
		# changed here are rolled back, and the cached rule lists must not keep pointing at them.
		cls.addClassCleanup(clear_rule_cache)
		super().setUpClass()

	def setUp(self):
		setup_document_numbering()

	def test_monthly_series_are_the_only_choice(self):
		for doctype, series in SERIES.items():
			field = frappe.get_meta(doctype).get_field("naming_series")
			self.assertEqual(field.options, series)
			self.assertEqual(field.default, series)
		self.assertTrue(frappe.get_meta("Delivery Note").get_field("naming_series").hidden)

	def test_month_setting_is_day_of_entry_and_read_only(self):
		self.assertFalse(
			frappe.db.get_single_value("Global Defaults", "use_posting_datetime_for_naming_documents")
		)
		field = frappe.get_meta("Global Defaults").get_field("use_posting_datetime_for_naming_documents")
		self.assertTrue(field.read_only)

	def test_setup_is_idempotent(self):
		setup_document_numbering()
		for rule in NAMING_RULES:
			name = find_rule(rule["document_type"], rule["conditions"])
			self.assertTrue(name)
			prefix = frappe.db.get_value("Document Naming Rule", name, "prefix")
			self.assertEqual(
				frappe.db.count(
					"Document Naming Rule", {"document_type": rule["document_type"], "prefix": prefix}
				),
				1,
			)

	def test_setup_keeps_counters(self):
		rule = set_rule_counter("BR.YY..MM.-", 7)
		setup_document_numbering()
		self.assertEqual(frappe.db.get_value("Document Naming Rule", rule, "counter"), 7)

	def test_each_kind_gets_its_number(self):
		set_rule_counter("BL.YY..MM.-", 0)
		set_rule_counter("BR.YY..MM.-", 0)
		set_rule_counter("AV.YY..MM.-", 0)
		with freeze_time("2031-12-10 10:00:00"):
			self.assertEqual(new_name("Delivery Note"), "BL3112-0001")
			self.assertEqual(new_name("Delivery Note", 1), "BR3112-1")
			self.assertEqual(new_name("Sales Invoice", 1), "AV3112-1")
			# A plain invoice is left to its naming series.
			self.assertEqual(new_name("Sales Invoice"), "FA 3112-0001")

	def test_delivery_note_without_a_rule_cannot_repeat_a_bl_number(self):
		rule = rule_of("BL.YY..MM.-")
		frappe.get_doc("Document Naming Rule", rule).db_set("disabled", 1)
		clear_rule_cache()
		try:
			self.assertTrue(new_name("Delivery Note").startswith("BL-SANS-REGLE-"))
		finally:
			frappe.get_doc("Document Naming Rule", rule).db_set("disabled", 0)
			clear_rule_cache()

	def test_delivery_note_counter_runs_across_months(self):
		rule = set_rule_counter("BL.YY..MM.-", 41)
		with freeze_time("2031-11-30 18:00:00"):
			self.assertEqual(new_name("Delivery Note"), "BL3111-0042")
		with freeze_time("2031-12-01 08:00:00"):
			self.assertEqual(new_name("Delivery Note"), "BL3112-0043")
		self.assertEqual(frappe.db.get_value("Document Naming Rule", rule, "counter"), 43)

	def test_invoice_series_restarts_each_month(self):
		with freeze_time("2031-01-31 18:00:00"):
			self.assertEqual(make_autoname(SERIES["Sales Invoice"]), "FA 3101-0001")
			self.assertEqual(make_autoname(SERIES["Sales Invoice"]), "FA 3101-0002")
		with freeze_time("2031-02-01 08:00:00"):
			self.assertEqual(make_autoname(SERIES["Sales Invoice"]), "FA 3102-0001")

	def test_month_is_the_day_of_entry_not_the_posting_date(self):
		set_rule_counter("AV.YY..MM.-", 2)
		with freeze_time("2031-12-01 09:00:00"):
			self.assertEqual(new_name("Sales Invoice", 1, posting_date="2031-11-30"), "AV3112-3")

	def test_amended_document_keeps_its_number(self):
		rule = set_rule_counter("BL.YY..MM.-", 42)
		self.assertEqual(new_name("Delivery Note", amended_from="BL3112-0042"), "BL3112-0042-1")
		self.assertEqual(frappe.db.get_value("Document Naming Rule", rule, "counter"), 42)

	def test_invoice_cannot_become_a_credit_note_once_saved(self):
		self.assertTrue(frappe.get_meta("Sales Invoice").get_field("is_return").set_only_once)

	def test_deleted_last_credit_note_draft_gives_its_number_back(self):
		rule = set_rule_counter("AV.YY..MM.-", 5)
		doc = frappe.new_doc("Sales Invoice")
		doc.update({"is_return": 1, "name": "AV3112-5"})
		give_back_last_rule_number(doc)
		self.assertEqual(frappe.db.get_value("Document Naming Rule", rule, "counter"), 4)

	def test_deleted_last_delivery_note_draft_gives_its_number_back(self):
		bl = set_rule_counter("BL.YY..MM.-", 42)
		br = set_rule_counter("BR.YY..MM.-", 7)
		doc = frappe.new_doc("Delivery Note")
		doc.name = "BL3112-0042"
		give_back_last_rule_number(doc)
		self.assertEqual(frappe.db.get_value("Document Naming Rule", bl, "counter"), 41)
		self.assertEqual(frappe.db.get_value("Document Naming Rule", br, "counter"), 7)
