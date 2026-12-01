"""Document numbers for the tenant (CHW-109).

Invoices and credit notes take a legal number when they are validated, one sequence per year
each: FA 2026-00001, AV 2026-00001 (Morocco Localization Settings, in fixtures; the logic is in
morocco_localization.invoice_numbering). Until then a draft is named BROUILLON-00012. Moroccan
rules: continuous numbers in date order, no gap, no reuse; a validated invoice is corrected by a
credit note, never cancelled.

The other sales documents continue the legacy system's numbers (examples below):

- Counter restarting each month: quotes D2612-0004, orders BC 2612-0012. Naming series (Property
  Setters on naming_series, in fixtures); the month is part of the prefix, so ERPNext starts a
  new counter each month by itself.
- One running counter with the month in front: delivery notes BL2612-0042, returns BR2612-7.
  A naming series cannot do that (its counter belongs to the prefix), so these are Document
  Naming Rules: the prefix takes the date, the counter lives in the rule. ERPNext applies a
  naming rule before the naming series, so a return never takes a BL number. The Delivery Note
  naming series (hidden) is only the required field's value: its prefix BL-SANS-REGLE- can never
  repeat a BL number, and shows at once if a delivery note was named without a rule.

The month of D, BC, BL and BR is the month the document is created, as in the legacy system:
Global Defaults "use posting datetime for naming documents" is set off here and read-only
(fixture). "Is return" is read-only on Delivery Note, so a number never changes sequence.

Amended documents keep their number with a suffix (BL2612-0042-1) as long as Document Naming
Settings keeps "Amend Counter". Deleting the draft that holds a rule's last number gives the
number back (morocco_localization). Deleting an earlier draft leaves a hole.

Series changes go through the fixture: Document Naming Settings writes the same Property Setters,
and the next migrate puts the fixture back.

The rules are created by code, not fixtures: a fixture carries the counter and could put it back
to an old value at a later migrate, which gives duplicate numbers. They start at 0.

At go-live:
- Invoices and credit notes start a new numbering: their counters stay at 0, and "Début de la
  numérotation" (numbering_start_date) is set to the go-live day in
  fixtures/morocco_localization_settings.json, so no invoice is dated before it. Set it in the
  fixture, not only in Desk: every migrate imports the fixture again. Keep a record of the switch: the last legacy number of each month, the first ERPNext
  number and its date. Legacy unpaid invoices are loaded as opening invoices, which keep their
  legacy number.
- BL, BR, BC and D continue the legacy numbers: the rule's Counter field for BL and BR, Document
  Naming Settings > Update Series Counter for the month's BC and D prefixes.
"""

import frappe

NAMING_RULES = (
	{
		"document_type": "Delivery Note",
		"prefix": "BL.YY..MM.-",
		"prefix_digits": 4,
		"conditions": [("is_return", "=", 0)],
	},
	{
		"document_type": "Delivery Note",
		"prefix": "BR.YY..MM.-",
		"prefix_digits": 1,
		"conditions": [("is_return", "=", 1)],
	},
)


def setup_document_numbering() -> None:
	"""Create the missing rules and number by day of entry. Runs at install and through a patch."""
	from morocco_localization.numbering import setup_document_naming_rules

	setup_document_naming_rules(NAMING_RULES)
	frappe.db.set_single_value("Global Defaults", "use_posting_datetime_for_naming_documents", 0)
