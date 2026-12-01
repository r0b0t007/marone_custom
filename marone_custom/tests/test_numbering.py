from contextlib import contextmanager
from unittest.mock import patch

import frappe
from frappe.model.naming import make_autoname, set_naming_from_document_naming_rule, set_new_name
from frappe.tests import IntegrationTestCase
from frappe.utils import get_datetime

from marone_custom.numbering import NAMING_RULES, setup_document_naming_rules

SERIES = {
	"Quotation": "D.YY..MM.-.####",
	"Sales Order": "BC .YY..MM.-.####",
	"Delivery Note": "BL.YY..MM.-.####",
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


def name_from_rules(doctype, is_return, **fields):
	doc = frappe.new_doc(doctype)
	doc.update({"is_return": is_return, **fields})
	set_naming_from_document_naming_rule(doc)
	return doc.name


def set_rule_counter(prefix, counter):
	rule = frappe.db.get_value("Document Naming Rule", {"prefix": prefix})
	frappe.db.set_value("Document Naming Rule", rule, "counter", counter)
	frappe.clear_document_cache("Document Naming Rule", rule)
	return rule


class TestNumbering(IntegrationTestCase):
	def setUp(self):
		setup_document_naming_rules()

	def test_monthly_series_are_the_only_choice(self):
		for doctype, series in SERIES.items():
			field = frappe.get_meta(doctype).get_field("naming_series")
			self.assertEqual(field.options, series)
			self.assertEqual(field.default, series)

	def test_setup_is_idempotent(self):
		setup_document_naming_rules()
		for doctype, prefix, _digits, _is_return in NAMING_RULES:
			self.assertEqual(
				frappe.db.count("Document Naming Rule", {"document_type": doctype, "prefix": prefix}), 1
			)

	def test_setup_keeps_counters(self):
		rule = set_rule_counter("BR.YY..MM.-", 7)
		setup_document_naming_rules()
		self.assertEqual(frappe.db.get_value("Document Naming Rule", rule, "counter"), 7)

	def test_each_kind_gets_its_prefix(self):
		set_rule_counter("BL.YY..MM.-", 0)
		set_rule_counter("BR.YY..MM.-", 0)
		set_rule_counter("AV.YY..MM.-", 0)
		with freeze_time("2026-12-10 10:00:00"):
			self.assertEqual(name_from_rules("Delivery Note", 0), "BL2612-0001")
			self.assertEqual(name_from_rules("Delivery Note", 1), "BR2612-1")
			self.assertEqual(name_from_rules("Sales Invoice", 1), "AV2612-1")
			# A plain invoice is left to its naming series.
			self.assertIsNone(name_from_rules("Sales Invoice", 0))

	def test_delivery_note_counter_runs_across_months(self):
		rule = set_rule_counter("BL.YY..MM.-", 41)
		with freeze_time("2026-11-30 18:00:00"):
			self.assertEqual(name_from_rules("Delivery Note", 0), "BL2611-0042")
		with freeze_time("2026-12-01 08:00:00"):
			self.assertEqual(name_from_rules("Delivery Note", 0), "BL2612-0043")
		self.assertEqual(frappe.db.get_value("Document Naming Rule", rule, "counter"), 43)

	def test_invoice_series_restarts_each_month(self):
		with freeze_time("2031-01-31 18:00:00"):
			self.assertEqual(make_autoname(SERIES["Sales Invoice"]), "FA 3101-0001")
			self.assertEqual(make_autoname(SERIES["Sales Invoice"]), "FA 3101-0002")
		with freeze_time("2031-02-01 08:00:00"):
			self.assertEqual(make_autoname(SERIES["Sales Invoice"]), "FA 3102-0001")

	def test_month_is_the_day_of_entry_not_the_posting_date(self):
		set_rule_counter("AV.YY..MM.-", 2)
		with freeze_time("2026-12-01 09:00:00"):
			self.assertEqual(name_from_rules("Sales Invoice", 1, posting_date="2026-11-30"), "AV2612-3")

	def test_amended_document_keeps_its_number(self):
		rule = set_rule_counter("BL.YY..MM.-", 42)
		doc = frappe.new_doc("Delivery Note")
		doc.amended_from = "BL2612-0042"
		set_new_name(doc)
		self.assertEqual(doc.name, "BL2612-0042-1")
		self.assertEqual(frappe.db.get_value("Document Naming Rule", rule, "counter"), 42)
