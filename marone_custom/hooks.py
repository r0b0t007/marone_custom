app_name = "marone_custom"
app_title = "Marone Custom"
app_publisher = "Fake Company SARL"
app_description = "Tenant configuration for MarOne Professional: fixtures and settings only"
app_email = "ahmedchioua@gmail.com"
app_license = "gpl-3.0"

# Apps
# ------------------

required_apps = ["erpnext", "hrms", "morocco_localization", "trade_import", "fake_company_brand"]

# Fixtures
# ------------------

# Role matrix v3 (owner-only purchasing and costs). The rights were set on test.local and exported.
ROLE_MATRIX_ROLES = ["Direction", "Gestionnaire", "Commercial", "Magasinier", "Propriétaire", "Comptable"]
ROLE_MATRIX_DOCTYPES = [
	"Account",
	"Address",
	"Bin",
	"Brand",
	"Company",
	"Contact",
	"Cost Center",
	"Currency",
	"Customer",
	"Customer Group",
	"Delivery Note",
	"Dossier Importation",
	"Fiscal Year",
	"GL Entry",
	"Item",
	"Item Group",
	"Item Price",
	"Journal Entry",
	"Landed Cost Voucher",
	"Letter Head",
	"Material Request",
	"Mode of Payment",
	"Payment Entry",
	"Payment Ledger Entry",
	"Payment Terms Template",
	"Price List",
	"Purchase Invoice",
	"Purchase Order",
	"Purchase Receipt",
	"Purchase Taxes and Charges Template",
	"Quotation",
	"Sales Invoice",
	"Sales Order",
	"Sales Person",
	"Sales Taxes and Charges Template",
	"Stock Entry",
	"Stock Ledger Entry",
	"Stock Reconciliation",
	"Supplier",
	"Supplier Group",
	"Supplier Quotation",
	"Terms and Conditions",
	"Territory",
	"Type Frais Importation",
	"UOM",
	"Warehouse",
]
ROLE_MATRIX_REPORTS = [
	"Accounts Payable",
	"Accounts Receivable",
	"General Ledger",
	"Gross Profit",
	"Purchase Register",
	"Sales Register",
	"Stock Balance",
	"Stock Ledger",
	"Stock Projected Qty",
]
# Tenant values for generic apps. Export with:
#   bench --site marone.localhost export-fixtures --app marone_custom

fixtures = [
	# Stock comptable flags: parallel ledger, BL before invoice, negative comptable stock.
	{"dt": "Trade Import Settings"},
	# Legacy company tag on Item (MarOne Professional / MonQuotidien / Non assigné).
	{"dt": "Custom Field", "filters": [["name", "in", ["Item-custom_societe_legacy"]]]},
	# Document numbers (CHW-109), see marone_custom/numbering.py: legal invoice and credit note
	# numbers at validation, one sequence per year; drafts named BROUILLON-.
	{"dt": "Morocco Localization Settings"},
	# Monthly series for quotes and orders, the month taken from the day of entry (setting kept
	# read-only); provisional series for invoice drafts. And the role matrix's hidden amounts:
	# every permlevel Property Setter (purchase costs at 1, selling prices on delivery notes and
	# orders at 2, see ROLE_MATRIX below).
	{
		"dt": "Property Setter",
		"or_filters": [
			[
				"name",
				"in",
				[
					f"{doctype}-naming_series-{prop}"
					for doctype in ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice")
					for prop in ("options", "default")
				]
				+ [
					"Delivery Note-naming_series-hidden",
					"Global Defaults-use_posting_datetime_for_naming_documents-read_only",
				],
			],
			["property", "=", "permlevel"],
		],
	},
	# Role matrix v3 (who does what, who sees costs): six roles, one role profile each, their rights
	# per document type (Custom DocPerm replaces the standard rights of those document types, so the
	# file also holds the standard roles' rows), and the reports limited to some roles.
	{"dt": "Role", "filters": [["name", "in", ROLE_MATRIX_ROLES]]},
	{"dt": "Role Profile", "filters": [["name", "in", ROLE_MATRIX_ROLES]]},
	{"dt": "Custom DocPerm", "filters": [["parent", "in", ROLE_MATRIX_DOCTYPES]]},
	{"dt": "Custom Role", "filters": [["report", "in", ROLE_MATRIX_REPORTS]]},
	# ERPNext shows the naming series again on a new delivery note, despite the hidden Property
	# Setter: hide it after ERPNext's refresh.
	{"dt": "Client Script", "filters": [["name", "in", ["Delivery Note - Série masquée"]]]},
]

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "marone_custom",
# 		"logo": "/assets/marone_custom/logo.png",
# 		"title": "Marone Custom",
# 		"route": "/marone_custom",
# 		"has_permission": "marone_custom.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `marone_custom/dock/marone_custom/marone_custom.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/marone_custom/css/marone_custom.css"
# app_include_js = "/assets/marone_custom/js/marone_custom.js"

# include js, css files in header of web template
# web_include_css = "/assets/marone_custom/css/marone_custom.css"
# web_include_js = "/assets/marone_custom/js/marone_custom.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "marone_custom/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "marone_custom/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "marone_custom.utils.jinja_methods",
# 	"filters": "marone_custom.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "marone_custom.install.before_install"
# Sets the tenant site language (French first). A System Settings fixture would pin ~80 unrelated fields.
# It also sets up the expense types (CHW-379); a patch does the same once on sites installed earlier.
after_install = "marone_custom.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "marone_custom.uninstall.before_uninstall"
# after_uninstall = "marone_custom.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "marone_custom.utils.before_app_install"
# after_app_install = "marone_custom.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "marone_custom.utils.before_app_uninstall"
# after_app_uninstall = "marone_custom.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "marone_custom.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "marone_custom.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "marone_custom.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["marone_custom.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# Cheque account for a company once ERPNext has created its chart (CHW-110, see install.py).
doc_events = {
	"Company": {"on_update": "marone_custom.install.company_saved"},
}

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"marone_custom.tasks.all"
# 	],
# 	"daily": [
# 		"marone_custom.tasks.daily"
# 	],
# 	"hourly": [
# 		"marone_custom.tasks.hourly"
# 	],
# 	"weekly": [
# 		"marone_custom.tasks.weekly"
# 	],
# 	"monthly": [
# 		"marone_custom.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "marone_custom.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "marone_custom.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "marone_custom.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "marone_custom.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["marone_custom.utils.before_request"]
# after_request = ["marone_custom.utils.after_request"]

# Job Events
# ----------
# before_job = ["marone_custom.utils.before_job"]
# after_job = ["marone_custom.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"marone_custom.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
