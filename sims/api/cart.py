
import frappe
from frappe import _
from frappe.utils import flt, nowdate, now_datetime, cint

from sims.utils import get_settings, get_item_stock_qty


def _require_client_role():
	roles = set(frappe.get_roles())
	if not roles.intersection({"SIMS Client", "SIMS Admin", "System Manager", "Administrator"}):
		frappe.throw(_("Only SIMS Client users can use the cart."), frappe.PermissionError)


@frappe.whitelist()
def get_catalog(search=None, item_group=None, limit=50):
	_require_client_role()
	limit = min(cint(limit) or 50, 200)
	filters = {"disabled": 0, "is_stock_item": 1}
	if item_group:
		filters["item_group"] = item_group

	or_filters = None
	if search:
		or_filters = [
			["item_code", "like", f"%{search}%"],
			["item_name", "like", f"%{search}%"],
			["description", "like", f"%{search}%"],
			["custom_part_number", "like", f"%{search}%"],
		]

	items = frappe.get_all(
		"Item",
		filters=filters,
		or_filters=or_filters,
		fields=[
			"name", "item_code", "item_name", "description", "stock_uom",
			"image", "item_group", "valuation_rate", "custom_part_number",
			"custom_condition", "custom_source", "custom_minimum_stock",
		],
		limit_page_length=limit,
		order_by="item_name asc",
	)

	for item in items:
		# Sum stock across all warehouses (no default warehouse required)
		item["available_qty"] = get_item_stock_qty(item.item_code)
		item["is_low_stock"] = 1 if (
			cint(item.get("custom_minimum_stock"))
			and item["available_qty"] <= flt(item.get("custom_minimum_stock"))
		) else 0
	return items


@frappe.whitelist()
def checkout(items, purpose=None, authority=None):
	"""Create and submit a Material Request from cart lines. Does not deduct stock."""
	_require_client_role()
	if isinstance(items, str):
		items = frappe.parse_json(items)
	if not items:
		frappe.throw(_("Cart is empty."))

	settings = get_settings()
	max_lines = cint(settings.max_requisition_lines or 40)
	if len(items) > max_lines:
		frappe.throw(_("Maximum of {0} item lines allowed.").format(max_lines))

	user = frappe.session.user
	full_name = frappe.db.get_value("User", user, "full_name") or user
	department = frappe.db.get_value("User", user, "custom_department") or ""
	company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Global Defaults", "default_company")
	if not company:
		frappe.throw(_("No Company set. Ask Admin to set Default Company in Global Defaults."))

	mr = frappe.new_doc("Material Request")
	mr.material_request_type = "Material Issue"
	mr.company = company
	mr.transaction_date = nowdate()
	mr.schedule_date = nowdate()
	mr.custom_client = full_name
	mr.custom_client_unit = department
	mr.custom_checkout_on = now_datetime()
	mr.custom_sims_status = "Draft"
	mr.custom_authority = authority or ""
	mr.custom_purpose = purpose or ""

	for row in items:
		item_code = row.get("item_code") or row.get("name")
		qty = flt(row.get("qty"))
		if not item_code or qty <= 0:
			frappe.throw(_("Invalid cart line: {0}").format(row))
		if not frappe.db.exists("Item", item_code):
			frappe.throw(_("Item {0} not found.").format(item_code))
		item = frappe.get_cached_doc("Item", item_code)
		if not cint(item.is_stock_item):
			frappe.throw(_("Item {0} is not a stock item.").format(item_code))
		# Warehouse left blank — stock is deducted from any warehouse at issue time
		mr.append("items", {
			"item_code": item_code,
			"item_name": item.item_name,
			"description": item.description or item.item_name,
			"qty": qty,
			"uom": item.stock_uom,
			"stock_uom": item.stock_uom,
			"schedule_date": nowdate(),
			"rate": flt(item.valuation_rate),
		})

	mr.insert(ignore_permissions=True)
	mr.submit()
	frappe.db.commit()

	return {
		"name": mr.name,
		"status": mr.custom_sims_status,
		"print_url": f"/printview?doctype=Material%20Request&name={mr.name}&format=SIMS%20Requisition%20Attachment&no_letterhead=1",
	}


@frappe.whitelist()
def my_requisitions(limit=20):
	_require_client_role()
	limit = min(cint(limit) or 20, 100)
	filters = {"owner": frappe.session.user}
	roles = set(frappe.get_roles())
	if roles.intersection({"SIMS Admin", "System Manager", "Supply Group Operator"}):
		filters = {}
	return frappe.get_all(
		"Material Request",
		filters=filters,
		fields=[
			"name", "transaction_date", "custom_sims_status", "custom_validity_status",
			"custom_valid_until", "custom_working_days_remaining", "custom_client",
			"custom_client_unit", "docstatus",
		],
		order_by="creation desc",
		limit_page_length=limit,
	)
