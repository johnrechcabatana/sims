app_name = "sims"
app_title = "SIMS"
app_publisher = "Bathala Solutions Inc."
app_description = "Supply Inventory Management System - Initial Local Deployment"
app_email = "cabatana.johnrech.g@gmail.com"
app_license = "MIT"

app_include_css = "/assets/sims/css/sims.css"
app_include_js = "/assets/sims/js/sims.js"

doctype_list_js = {
	"Material Request": "public/js/material_request_list.js",
	"Item": "public/js/item_list.js",
}

doctype_js = {
	"Material Request": "public/js/material_request.js",
	"Stock Entry": "public/js/stock_entry.js",
	"Item": "public/js/item.js",
}

after_install = "sims.install.after_install"
after_migrate = "sims.install.after_migrate"

boot_session = "sims.boot.boot_session"

permission_query_conditions = {
	"Material Request": "sims.permissions.get_material_request_permission_query_conditions",
}

has_permission = {
	"Material Request": "sims.permissions.material_request_has_permission",
}

doc_events = {
	"Material Request": {
		"validate": "sims.api.requisition.validate_material_request",
		"on_submit": "sims.api.requisition.on_submit_material_request",
		"on_cancel": "sims.api.requisition.on_cancel_material_request",
	},
	"Stock Entry": {
		"validate": "sims.api.issue.validate_stock_entry",
		"on_submit": "sims.api.issue.on_submit_stock_entry",
		"on_cancel": "sims.api.issue.on_cancel_stock_entry",
	},
	"Item": {
		"before_naming": "sims.api.inventory.before_naming_item",
		"validate": "sims.api.inventory.validate_item",
	},
	"User": {
		"validate": "sims.api.user.sync_sims_module_profile",
	},
}

scheduler_events = {
	"daily": [
		"sims.api.requisition.update_validity_statuses",
	],
}

fixtures = []


jinja = {
	"methods": [
		"sims.utils.make_qr_data_uri",
		"sims.utils.make_barcode_data_uri",
		"sims.utils.get_settings",
		"sims.utils.classify_transfer_lines",
	],
}
