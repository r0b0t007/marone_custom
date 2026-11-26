from marone_custom.install import setup_expense_claim_types


def execute():
	"""Sites installed before CHW-379: create the French expense types once (new sites do it at install)."""
	setup_expense_claim_types()
