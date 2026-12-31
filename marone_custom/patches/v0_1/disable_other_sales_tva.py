from marone_custom.install import disable_other_sales_tva


def execute():
	"""Sites installed before (CHW-395): the sales tax templates other than the default are disabled, once."""
	disable_other_sales_tva()
