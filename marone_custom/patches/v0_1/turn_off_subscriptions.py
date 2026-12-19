from marone_custom.install import turn_off_subscriptions


def execute():
	"""Sites installed before (CHW-109): ERPNext's subscriptions switch is turned off, once."""
	turn_off_subscriptions()
