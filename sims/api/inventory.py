
import frappe
from frappe import _
from frappe.utils import flt, cint

from sims.utils import get_item_stock_qty, is_sims_item_code, next_sims_item_code


def before_naming_item(doc, method=None):
	"""Auto-generate Item ID as YYYY.MM.DD.######. User never enters item_code."""
	if doc.get("name") and not doc.is_new():
		return
	# Keep a valid already-assigned SIMS id (e.g. import pre-set)
	if is_sims_item_code(doc.get("item_code")):
		doc.item_code = str(doc.item_code).strip()
		doc.naming_series = ""
		doc.name = doc.item_code
		return
	# Clear placeholders / free-text SKU / blank — always generate
	doc.item_code = next_sims_item_code()
	doc.naming_series = ""
	doc.name = doc.item_code


def validate_item(doc, method=None):
	if cint(doc.get("custom_minimum_stock") or 0) < 0:
		frappe.throw(_("Minimum stock cannot be negative."))
	# item_code is system-assigned; never require user input
	if not doc.get("item_code"):
		doc.item_code = next_sims_item_code()
		doc.name = doc.item_code
	elif doc.is_new() and not is_sims_item_code(doc.item_code):
		doc.item_code = next_sims_item_code()
		doc.name = doc.item_code


def ensure_item_naming():
	"""Use Item Code naming so SIMS can assign YYYY.MM.DD.###### IDs."""
	frappe.db.set_default("item_naming_by", "Item Code")
	if frappe.db.exists("DocType", "Stock Settings"):
		try:
			frappe.db.set_single_value("Stock Settings", "item_naming_by", "Item Code", update_modified=False)
		except Exception:
			frappe.db.set_value(
				"Stock Settings", "Stock Settings", "item_naming_by", "Item Code", update_modified=False
			)


@frappe.whitelist()
def get_low_stock_items(limit=100):
	limit = min(cint(limit) or 100, 500)
	items = frappe.db.sql(
		"""
		select
			i.name as item_code,
			i.item_name,
			i.item_group,
			i.stock_uom,
			i.valuation_rate,
			i.custom_minimum_stock as minimum_stock,
			i.custom_part_number,
			i.custom_condition,
			coalesce(sum(b.actual_qty), 0) as actual_qty
		from `tabItem` i
		left join `tabBin` b on b.item_code = i.name
		where i.disabled = 0
			and i.is_stock_item = 1
			and ifnull(i.custom_minimum_stock, 0) > 0
		group by i.name
		having actual_qty <= i.custom_minimum_stock
		order by actual_qty asc
		limit %s
		""",
		(limit,),
		as_dict=True,
	)
	return items


@frappe.whitelist()
def get_inventory_summary():
	total_items = frappe.db.count("Item", {"disabled": 0, "is_stock_item": 1})
	low_stock = len(get_low_stock_items(500))
	valuation = frappe.db.sql(
		"""
		select coalesce(sum(b.actual_qty * b.valuation_rate), 0)
		from `tabBin` b
		inner join `tabItem` i on i.name = b.item_code
		where i.disabled = 0
		"""
	)[0][0]
	open_req = frappe.db.count(
		"Material Request",
		{"docstatus": 1, "custom_sims_status": ["in", ["Submitted", "Ready for Withdrawal"]]},
	)
	released = frappe.db.count(
		"Material Request",
		{"docstatus": 1, "custom_sims_status": "Released"},
	)
	near_expiry = frappe.db.count(
		"Material Request",
		{"docstatus": 1, "custom_validity_status": "Near Expiry", "custom_sims_status": ["!=", "Released"]},
	)
	expired = frappe.db.count(
		"Material Request",
		{"docstatus": 1, "custom_sims_status": "Expired"},
	)
	return {
		"total_items": total_items,
		"low_stock": low_stock,
		"inventory_value": flt(valuation),
		"open_requisitions": open_req,
		"released": released,
		"near_expiry": near_expiry,
		"expired": expired,
	}
