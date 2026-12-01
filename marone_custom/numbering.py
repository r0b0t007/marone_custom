"""Document numbers that continue the legacy system's (CHW-109).

The legacy system numbers sales documents in two ways, and ERPNext keeps both (numbers below are
examples):

- Counter restarting each month: quotes D2612-0004, orders BC 2612-0012, invoices FA 2612-0031.
  These are naming series (Property Setters on naming_series, in fixtures). The month is part of
  the series prefix, so ERPNext starts a new counter each month by itself.
- One running counter with the month in front: delivery notes BL2612-0042, returns BR2612-7,
  credit notes AV2612-3. A naming series cannot do that (its counter belongs to the prefix), so
  these are Document Naming Rules: the prefix takes the date, the counter lives in the rule.
  ERPNext applies a naming rule before the naming series, so a return or credit note never takes
  a BL or FA number. "Is return" cannot change once a document is saved (read-only on Delivery
  Note in ERPNext, set only once on Sales Invoice by fixture), so a number never changes sequence. The Delivery Note naming series (hidden) is only the required field's value:
  its prefix BL-SANS-REGLE- can never repeat a BL number, and shows at once if a delivery note
  was named without a rule.

The month is the month the document is created, as in the legacy system: Global Defaults "use
posting datetime for naming documents" is set off here and read-only (fixture). A back-dated
invoice keeps the number order of the day it is entered.

Amended documents keep their number with a suffix (FA 2612-0031-1) as long as Document Naming
Settings keeps "Amend Counter". Deleting the draft that holds the last number gives the number
back, for the rules too (morocco_localization). Deleting an earlier draft leaves a hole.

Series changes go through the fixture: Document Naming Settings writes the same Property Setters,
and the next migrate puts the fixture back.

The rules are created by code, not fixtures: a fixture carries the counter and could put it back
to an old value at a later migrate, which gives duplicate numbers. They start at 0. At go-live,
set each counter to the legacy system's last number: the rule's Counter field for BL, BR and AV,
and Document Naming Settings > Update Series Counter for the month's FA, BC and D prefixes.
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
	{
		"document_type": "Sales Invoice",
		"prefix": "AV.YY..MM.-",
		"prefix_digits": 1,
		"conditions": [("is_return", "=", 1)],
	},
)


def setup_document_numbering() -> None:
	"""Create the missing rules and number by day of entry. Runs at install and through a patch."""
	from morocco_localization.numbering import setup_document_naming_rules

	setup_document_naming_rules(NAMING_RULES)
	frappe.db.set_single_value("Global Defaults", "use_posting_datetime_for_naming_documents", 0)
