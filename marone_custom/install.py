import frappe

TENANT_LANGUAGE = "fr"


def after_install() -> None:
	"""Set the tenant site language (French first). Settings value only, no business logic."""
	frappe.db.set_single_value("System Settings", "language", TENANT_LANGUAGE)
