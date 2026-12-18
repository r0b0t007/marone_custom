from marone_custom.install import rename_default_uom_or_log


def execute():
	"""Sites installed before (CHW-109): ERPNext's « Nos » becomes « Unité », once, with every article
	and document that uses it. A site whose setup wizard has not run yet has no « Nos »."""
	rename_default_uom_or_log()
