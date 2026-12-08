import frappe

from marone_custom.install import setup_customer_groups


def execute():
	"""Sites installed before the customer groups (CHW-109): create the French groups and delete
	ERPNext's unused default ones, once. A site whose setup wizard has not run yet gets them from the
	wizard."""
	if frappe.is_setup_complete():
		setup_customer_groups()
