from marone_custom.install import setup_payment_approvals


def execute():
	"""Sites installed before CHW-110: credit-limit role and cheque account once (new sites do it at install)."""
	setup_payment_approvals()
