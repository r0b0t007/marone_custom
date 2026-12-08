from marone_custom.install import setup_customer_groups


def execute():
	"""Sites installed before the customer groups (CHW-109): create the French groups and delete
	ERPNext's unused English ones, once (new sites do it at install)."""
	setup_customer_groups()
