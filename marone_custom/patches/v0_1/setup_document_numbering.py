from marone_custom.numbering import setup_document_numbering


def execute():
	"""Document numbering that continues the legacy system's (CHW-109), on sites installed before."""
	setup_document_numbering()
