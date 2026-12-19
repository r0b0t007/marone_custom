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
# Tenant values for generic apps. Export with:
#   bench --site marone.localhost export-fixtures --app marone_custom

# The sales documents whose forms the fixtures below adjust. The leading underscore keeps it from
# being read as a hook.
_SALES_DOCTYPES = ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice")
# Unused on the client form (a hidden section hides its fields): loyalty, withholding tax, the tax
# number (the ICE it held moved to the ICE field, patch move_ice_from_tax_id) and the tax category,
# multi-company settings, rarely used details, and the ways to stop a client other than « Désactivé ».
_CUSTOMER_HIDDEN = (
	"loyalty_points_tab",
	"tax_id",
	"tax_category",
	"tax_withholding_group",
	"tax_withholding_category",
	"internal_customer_section",
	"companies",
	"company_restrictions_section",
	"alias",
	"gender",
	"market_segment",
	"industry",
	"language",
	"is_frozen",
	"block_customer_section",
)
# On sales invoices: loyalty points and withholding tax (its section shows only once it is applied).
_INVOICE_HIDDEN = ("loyalty_points_redemption", "apply_tds")
# Features MarOne does not use (owner, 2026-12-12), hidden where they show (a hidden section or tab
# hides its fields): lots and serial numbers, article variants, counter sales (POS), the client's
# own order number, rejected goods at receipt, fixed assets on articles, and, unused by design,
# manufacturing and subcontracting, quality inspection, drop shipping, customer-provided articles,
# alternative articles, deferred accounting, putaway rules, the client and supplier portals,
# internal suppliers and company restrictions (one company), tax categories on purchases (as on
# sales), warranty and end of life. Kept: transport details on the BL (own trucks), sales partners
# and commissions, automatic repetition (on orders only), delivery-fee rules, and withholding tax
# on purchases.
_UNUSED_HIDDEN = {
	"Item": (
		"is_fixed_asset",
		"has_variants",
		"variants_section",
		"serial_nos_and_batches",
		"is_customer_provided_item",
		"allow_alternative_item",
		"warranty_period",
		"end_of_life",
		"manufacturing",
		"quality_tab",
		"deferred_accounting_section",
		"customer_details",
		"delivered_by_supplier",
		"company_restrictions_section",
	),
	"Customer": ("portal_users_tab",),
	# Prospect: industry and market segment as on the client form, and the owner (a user the sales
	# profiles cannot list).
	"Prospect": ("industry", "market_segment", "prospect_owner"),
	"Supplier": ("portal_users_tab", "is_internal_supplier", "company_restrictions_section", "tax_category"),
	# The order, simplified like the quote (owner, 2026-12-14): territory, own company address and
	# contact, dispatch address, projects; on its lines the same as the quote, plus drop shipping, serial numbers,
	# manufacturing, the delivery schedule and the links to material requests and supplier orders
	# (still filled when ordering from it). The cost center follows ERPNext's accounting dimensions
	# switch (Accounts Settings, off), left to the accountant; sales partners and commissions follow
	# ERPNext's commission tracking switch (Selling Settings). Automatic repetition stays.
	"Sales Order": (
		"is_subcontracted",
		"po_no",
		"territory",
		"col_break46",
		"dispatch_address_name",
		"dispatch_address",
		"project",
	),
	"Sales Order Item": (
		"against_blanket_order",
		"blanket_order",
		"blanket_order_rate",
		"shopping_cart_section",
		"page_break",
		"margin_type",
		"margin_rate_or_amount",
		"rate_with_margin",
		"base_rate_with_margin",
		"item_weight_details",
		"drop_ship_section",
		"ensure_delivery_based_on_produced_serial_no",
		"manufacturing_section_section",
		"production_plan_qty",
		"work_order_qty",
		"sales_order_schedule_section",
		"inter_transfer_reference_section",
		"project",
	),
	# The delivery note, simplified like the order (owner, 2026-12-14): territory, own company address
	# and contact, dispatch address, installation, automatic repetition (its menu entry is turned off
	# below; orders keep it) and the inter-company reference; on its lines, the barcode (scanning
	# may come back with the header's), weights, page breaks, lots and serial numbers, quality
	# inspection, installed quantity and the expense account. With perpetual inventory on, that account
	# is required at submit and comes from the article's, item group's or brand's « Compte COGS par
	# défaut », else the company's « Compte de charges (achats) par défaut » (default_expense_account):
	# that company default must stay set to an expense account, or a delivery note cannot be fixed on
	# the form. Transport details, instructions and printing without amounts stay.
	"Delivery Note": (
		"customer_po_details",
		"territory",
		"company_address_section",
		"dispatch_address_name",
		"dispatch_address",
		"per_installed",
		"auto_repeat_section",
		"inter_company_reference",
	),
	"Delivery Note Item": (
		"barcode",
		"has_item_scanned",
		"item_weight_details",
		"page_break",
		"section_break_40",
		"section_break_qyjv",
		"actual_batch_qty",
		"quality_inspection",
		"installed_qty",
		"accounting_details_section",
	),
	# The invoice, simplified like the delivery note (owner, 2026-12-19): territory, own company
	# address and contact, dispatch address, automatic repetition (its menu entry is turned off
	# below) and the inter-company reference; on its lines, the barcode, weights, page breaks, drop
	# shipping, POS invoice references, deferred revenue, asset sale fields (an asset is sold from
	# the Asset form, which fills them) and the withholding tax category (withholding waits for the
	# accountant). Subscriptions follow ERPNext's switch, turned off at install (install.py); the
	# applied pricing rules show only when a rule applied (below). The accounting details
	# (receivable account, income account), credit notes, advance payments and the terms tab stay.
	# « Update stock » too (owner, 2026-12-19): a delivery note comes before every invoice
	# (trade_import's require_delivery_note_before_invoice), so goods move and come back through
	# delivery notes and their returns, never through the invoice; its warehouses and stock
	# details follow it.
	"Sales Invoice": (
		"is_pos",
		"customer_po_details",
		"time_sheet_list",
		"territory",
		"company_address_section",
		"dispatch_address_name",
		"dispatch_address",
		"automation_section",
		"inter_company_invoice_reference",
		"update_stock",
	),
	"Sales Invoice Item": (
		"barcode",
		"has_item_scanned",
		"section_break_18",
		"page_break",
		"drop_ship",
		"pos_invoice",
		"pos_invoice_item",
		"deferred_revenue",
		"asset",
		"finance_book",
		"tax_withholding_category",
	),
	"Purchase Order": ("is_subcontracted", "raw_material_details", "tax_category"),
	"Purchase Receipt": ("rejected_warehouse", "apply_putaway_rule", "raw_material_details", "tax_category"),
	"Purchase Invoice": ("rejected_warehouse", "raw_materials_supplied", "tax_category"),
	"Stock Entry": ("inspection_required", "apply_putaway_rule"),
	# The quote, simplified for the sales team (owner, 2026-12-13): no CRM opportunity, territory
	# (still copied from the client), automatic repetition (kept on orders; its menu entry is turned
	# off below), own company address (still filled for the print); the payment terms and conditions
	# tab shows only once something fills it (below); on its lines, alternative articles, blanket
	# orders, web-shop notes, page breaks, margins above the list price and weights.
	# Discounts and margins on lines already follow ERPNext's switch (Accounts Settings, off): the
	# margins stay hidden if it is turned on.
	"Quotation": (
		"opportunity",
		"territory",
		"auto_repeat_section",
		"company_address_section",
	),
	"Quotation Item": (
		"is_alternative",
		"against_blanket_order",
		"blanket_order",
		"blanket_order_rate",
		"shopping_cart_section",
		"page_break",
		"margin_type",
		"margin_rate_or_amount",
		"rate_with_margin",
		"base_rate_with_margin",
		"item_weight_details",
	),
}

fixtures = [
	# Stock comptable flags: parallel ledger, BL before invoice, negative comptable stock.
	{"dt": "Trade Import Settings"},
	# Legacy company tag on Item (MarOne Professional / MonQuotidien / Non assigné).
	{"dt": "Custom Field", "filters": [["name", "in", ["Item-custom_societe_legacy"]]]},
	# Document numbers (CHW-109), see marone_custom/numbering.py: legal invoice and credit note
	# numbers at validation, one sequence per year; drafts named BROUILLON-. And cheques received
	# go to their own account until cashed (CHW-110, account and mode of payment left at their
	# defaults).
	{"dt": "Morocco Localization Settings"},
	# Monthly series for quotes and orders, the month taken from the day of entry (setting kept
	# read-only); provisional series for invoice drafts.
	{
		"dt": "Property Setter",
		"filters": [
			[
				"name",
				"in",
				[
					f"{doctype}-naming_series-{prop}"
					for doctype in _SALES_DOCTYPES
					for prop in ("options", "default")
				]
				+ [
					"Delivery Note-naming_series-hidden",
					"Global Defaults-use_posting_datetime_for_naming_documents-read_only",
					# Customers are billed in MAD (CHW-109): left empty, the billing currency gives
					# way to the document's currency, which defaults to the company's (MAD). Hidden on
					# the customer form and list, and left out of the default import template.
					"Customer-default_currency-in_list_view",
					"Customer-default_currency-hidden",
					"Customer-default_currency-in_import_template",
					# Every quote and order is a sale (CHW-109): ERPNext's order type stays on its
					# default « Ventes ». « Entretien » would drop the delivery note from the order and
					# « Panier » belongs to the web shop, which is not installed. Hidden on the forms,
					# out of the quotes list filters, and « Ventes » as the only option, so a save (an API
					# call, for example) cannot set another one. Frappe skips that check while importing:
					# only Data Import's own warning about an unknown value stands in the way.
					"Quotation-order_type-hidden",
					"Quotation-order_type-in_standard_filter",
					"Quotation-order_type-options",
					"Sales Order-order_type-hidden",
					"Sales Order-order_type-options",
				]
				# Sales forms (CHW-109), on quotes, orders, delivery notes and invoices. ERPNext shows the
				# exchange rates and the amounts in company currency only for another currency
				# (Fake Company Brand makes it do so for every document opened, not only the first).
				# - Shown only when the document is not in MAD: the currency, which ERPNext always shows,
				#   and the taxes total in company currency, which ERPNext shows again on every draft.
				# - Hidden, unused: barcode scan (may come back), incoterm, tax category, coupon, referral
				#   partner, competitors, UTM analytics, supplier quotation. Prices are always rounded to
				#   the dirham: the rounding adjustment and the switch that disables it are hidden too.
				#   The per-article tax breakdown repeats the taxes table (one TVA rate per article).
				# - The quote's customer name shows only when it differs from the party (a prospect's
				#   code); ERPNext compares it with a field quotes do not have, so always showed it.
				# A name for a field a doctype lacks matches nothing.
				+ [
					f"{doctype}-{field}-depends_on"
					for doctype in _SALES_DOCTYPES
					for field in ("currency", "base_total_taxes_and_charges")
				]
				+ [
					f"{doctype}-{field}-hidden"
					for doctype in _SALES_DOCTYPES
					for field in (
						"scan_barcode",
						"incoterm",
						"tax_category",
						"coupon_code",
						"referral_sales_partner",
						"competitors",
						"utm_source",
						"utm_medium",
						"utm_campaign",
						"utm_content",
						"supplier_quotation",
						"rounding_adjustment",
						"disable_rounded_total",
						"sec_tax_breakup",
					)
				]
				+ ["Quotation-customer_name-depends_on"]
				# The terms tab of quotes, orders and delivery notes (CHW-109): shown once a template or
				# text fills it, so terms set as a default later, which print and pass on, do not stay out
				# of sight. The invoice's applied pricing rules show only when a rule applied, so a price
				# that a rule changed keeps its reason. No automatic repetition of quotes, delivery notes
				# and invoices: « Répéter » leaves their menu (orders keep it).
				+ [
					"Quotation-terms_tab-depends_on",
					"Sales Order-payment_schedule_section-depends_on",
					"Delivery Note-terms_tab-depends_on",
					"Sales Invoice-pricing_rule_details-depends_on",
					"Quotation-main-allow_auto_repeat",
					"Delivery Note-main-allow_auto_repeat",
					"Sales Invoice-main-allow_auto_repeat",
				]
				# Client form and invoices (CHW-109): no loyalty programme, no withholding tax (TDS/TCS),
				# one company, ICE instead of the tax number. Hidden, unused fields.
				+ [f"Customer-{field}-hidden" for field in _CUSTOMER_HIDDEN]
				+ [f"Sales Invoice-{field}-hidden" for field in _INVOICE_HIDDEN]
				# Clients are imported with their ICE, not ERPNext's tax number. The copy of the tax
				# number on orders, delivery notes and invoices is hidden by ERPNext's own switch
				# (Selling Settings, hide_tax_id, in role_matrix.json), which stops printing it too.
				+ ["Customer-tax_id-in_import_template"]
				# ICE, IF and RC with the client's name and type, in « Détails » (CHW-109): the Tax tab
				# is hidden for the Commercial role (client script below), who still types the ICE.
				+ ["Customer-ice-insert_after"]
				# Unused features, hidden on the forms (see _UNUSED_HIDDEN).
				+ [
					f"{doctype}-{field}-hidden"
					for doctype, fields in _UNUSED_HIDDEN.items()
					for field in fields
				],
			]
		],
	},
	# ERPNext shows the naming series again on a new delivery note, despite the hidden Property
	# Setter: hide it after ERPNext's refresh. The Commercial and Magasinier roles see six fewer tabs
	# on the client form (CHW-109). « Devis pour » offers a client or a prospect only.
	{
		"dt": "Client Script",
		"filters": [
			[
				"name",
				"in",
				[
					"Delivery Note - Série masquée",
					"Customer - Onglets du commercial",
					"Quotation - Devis pour",
				],
			]
		],
	},
	# Brand (CHW-123): name, logos (public/images/brand), colours, font, login and e-mail texts,
	# applied by fake_company_brand.branding. Also holds the Flow switch (CHW-386, Flow hidden).
	{"dt": "Fake Company Brand Settings"},
]

# Role matrix (CHW-110): roles, profiles, rights, hidden costs and selling prices, report roles and
# a few settings, applied by fake_company_brand's engine after every migrate. See the file.
role_matrix = ["role_matrix.json"]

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
# On a new site the setup wizard runs after the apps are installed and creates the customer group
# tree: the trade groups are set up once it is done (CHW-109).
setup_wizard_complete = "marone_custom.install.after_setup_wizard"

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
