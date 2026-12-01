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
  a BL or FA number. The Delivery Note naming series (BL...) is only the required field's value:
  every delivery note is named by a rule, and the BL counter lives in the rule alone.

The month is the month the document is created, as in the legacy system (Global Defaults
"use posting datetime for naming documents" stays off): a back-dated invoice keeps the number
order of the day it is entered.

Amended documents keep their number with a suffix (FA 2612-0031-1) as long as Document Naming
Settings keeps "Amend Counter". Deleting a draft BL, BR or AV leaves a hole in that sequence:
Frappe only rolls back naming series counters, not naming rule counters.

Series changes go through the fixture: Document Naming Settings writes the same Property Setters,
and the next migrate puts the fixture back.

The rules are created here, not as fixtures: a fixture carries the counter and could put it back
to an old value at a later migrate, which gives duplicate numbers. They start at 0. At go-live,
set each counter to the legacy system's last number: the rule's Counter field for BL, BR and AV,
and Document Naming Settings > Update Series Counter for the month's FA, BC and D prefixes.
"""

import frappe

# (document type, prefix, digits, is_return)
NAMING_RULES = (
	("Delivery Note", "BL.YY..MM.-", 4, 0),
	("Delivery Note", "BR.YY..MM.-", 1, 1),
	("Sales Invoice", "AV.YY..MM.-", 1, 1),
)


def setup_document_naming_rules() -> None:
	"""Create the missing rules. Runs at install and through a patch; never changes a counter."""
	for doctype, prefix, digits, is_return in NAMING_RULES:
		if frappe.db.exists("Document Naming Rule", {"document_type": doctype, "prefix": prefix}):
			continue
		frappe.get_doc(
			{
				"doctype": "Document Naming Rule",
				"document_type": doctype,
				"prefix": prefix,
				"prefix_digits": digits,
				"priority": 1,
				"conditions": [{"field": "is_return", "condition": "=", "value": str(is_return)}],
			}
		).insert(ignore_permissions=True)
