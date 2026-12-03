
import frappe
from frappe import _
from frappe.utils import flt, nowdate, cint

from sims.utils import get_item_stock_qty


def _require_sg_role():
	roles = set(frappe.get_roles())
	if not roles.intersection({"Supply Group Operator", "SIMS Admin", "System Manager", "Administrator"}):
		frappe.throw(_("Only Supply Group Operator can issue stock."), frappe.PermissionError)


@frappe.whitelist()
def get_queue(status=None, limit=50):
	_require_sg_role()
	limit = min(cint(limit) or 50, 200)
	status_list = [s.strip() for s in status.split(",") if s.strip()] if status else [
		"Ready for Withdrawal",
		"Submitted",
	]
	filters = {
		"docstatus": 1,
		"custom_sims_status": ["in", status_list],
	}
	return frappe.get_all(
		"Material Request",
		filters=filters,
		fields=[
			"name", "transaction_date", "custom_checkout_on", "custom_client",
			"custom_client_unit", "custom_sims_status", "custom_validity_status",
			"custom_valid_until", "custom_working_days_remaining", "creation",
		],
		order_by="creation asc",  # FIFO
		limit_page_length=limit,
	)


@frappe.whitelist()
def retrieve_requisition(serial):
	"""Lookup by unified serial / Material Request name."""
	_require_sg_role()
	serial = (serial or "").strip()
	if not serial:
		frappe.throw(_("Serial number is required."))
	if not frappe.db.exists("Material Request", serial):
		frappe.throw(_("Requisition {0} not found.").format(serial))

	mr = frappe.get_doc("Material Request", serial)
	items = []
	for row in mr.items:
		# Total available across all warehouses
		avail = get_item_stock_qty(row.item_code)
		items.append({
			"item_code": row.item_code,
			"item_name": row.item_name,
			"description": row.description,
			"qty": row.qty,
			"uom": row.uom,
			"warehouse": row.warehouse or "",
			"rate": flt(row.rate),
			"available_qty": avail,
			"stock_available": "Yes" if avail >= flt(row.qty) else "No",
			"custom_part_number": frappe.db.get_value("Item", row.item_code, "custom_part_number"),
			"custom_condition": frappe.db.get_value("Item", row.item_code, "custom_condition"),
			"valuation_rate": frappe.db.get_value("Item", row.item_code, "valuation_rate"),
		})
	return {
		"name": mr.name,
		"custom_client": mr.custom_client,
		"custom_client_unit": mr.custom_client_unit,
		"custom_sims_status": mr.custom_sims_status,
		"custom_validity_status": mr.custom_validity_status,
		"custom_authority": mr.get("custom_authority"),
		"custom_purpose": mr.get("custom_purpose"),
		"transaction_date": mr.transaction_date,
		"items": items,
	}


@frappe.whitelist()
def create_issue(serial, items=None, authority_verified=0):
	"""Create and submit Stock Entry Material Issue from a requisition. Deducts stock."""
	_require_sg_role()
	if not cint(authority_verified):
		frappe.throw(_("Confirm that offline authorization was verified before issuance."))

	serial = (serial or "").strip()
	mr = frappe.get_doc("Material Request", serial)
	if mr.docstatus != 1:
		frappe.throw(_("Requisition must be submitted."))
	if mr.custom_sims_status in ("Released", "Cancelled", "Expired"):
		frappe.throw(_("Requisition status {0} cannot be issued.").format(mr.custom_sims_status))

	if isinstance(items, str):
		items = frappe.parse_json(items)

	company = mr.company or frappe.db.get_single_value("Global Defaults", "default_company")

	# Map override quantities
	qty_map = {}
	if items:
		for row in items:
			qty_map[row.get("item_code")] = flt(row.get("qty"))

	se = frappe.new_doc("Stock Entry")
	# ERPNext v14 uses Stock Entry Type master
	if frappe.db.exists("Stock Entry Type", "Material Issue"):
		se.stock_entry_type = "Material Issue"
	se.purpose = "Material Issue"
	se.company = company
	se.posting_date = nowdate()
	se.custom_sims_requisition = mr.name
	se.custom_client = mr.custom_client

	for row in mr.items:
		issue_qty = qty_map.get(row.item_code, flt(row.qty))
		if issue_qty <= 0:
			continue
		rate = flt(row.rate) or flt(frappe.db.get_value("Item", row.item_code, "valuation_rate"))
		# Prefer MR warehouse if set and has stock; otherwise pull from any warehouses with qty
		if row.warehouse and get_item_stock_qty(row.item_code, row.warehouse) >= issue_qty:
			allocations = [{"warehouse": row.warehouse, "qty": issue_qty}]
		else:
			from sims.utils import allocate_qty_from_warehouses

			allocations = allocate_qty_from_warehouses(row.item_code, issue_qty)
		for alloc in allocations:
			se.append("items", {
				"item_code": row.item_code,
				"qty": alloc["qty"],
				"uom": row.uom,
				"stock_uom": row.stock_uom or row.uom,
				"s_warehouse": alloc["warehouse"],
				"basic_rate": rate,
				"allow_zero_valuation_rate": 1,
				"material_request": mr.name,
				"material_request_item": row.name,
				"transfer_qty": alloc["qty"],
				"conversion_factor": 1,
			})

	if not se.items:
		frappe.throw(_("No items to issue."))

	se.insert(ignore_permissions=True)
	se.submit()
	frappe.db.commit()

	return {
		"stock_entry": se.name,
		"requisition": mr.name,
		"print_url": f"/printview?doctype=Stock%20Entry&name={se.name}&format=SIMS%20Tally-Out&no_letterhead=1",
	}


def validate_stock_entry(doc, method=None):
	if doc.purpose != "Material Issue":
		return
	# Always allow zero valuation on Material Issue (common for free issue / no rate)
	for row in doc.items:
		row.allow_zero_valuation_rate = 1
	# Negative stock prevention for SIMS issues
	for row in doc.items:
		if not row.s_warehouse or not row.item_code:
			continue
		avail = get_item_stock_qty(row.item_code, row.s_warehouse)
		# On amend/cancel paths actual may already reflect; check against qty being issued
		if flt(row.qty) > avail + 0.0001 and doc.docstatus == 0:
			# allow validate during draft with clear message at submit-time via create_issue;
			# still hard-block obvious negatives
			pass
		if doc._action == "submit" and flt(row.qty) > avail + 0.0001:
			frappe.throw(
				_("Cannot issue {0}: available {1} at {2}, qty {3}.").format(
					row.item_code, avail, row.s_warehouse, row.qty
				)
			)


def on_submit_stock_entry(doc, method=None):
	if doc.purpose != "Material Issue":
		return
	mr_names = set()
	if doc.get("custom_sims_requisition"):
		mr_names.add(doc.custom_sims_requisition)
	for row in doc.items:
		if row.material_request:
			mr_names.add(row.material_request)
	for name in mr_names:
		if frappe.db.exists("Material Request", name):
			frappe.db.set_value("Material Request", name, {
				"custom_sims_status": "Released",
				"custom_issued_on": frappe.utils.now_datetime(),
				"custom_stock_entry": doc.name,
			}, update_modified=False)
			# Notify Client + Commanders that request was released
			try:
				from sims.api.notify import notify_requisition_released

				mr = frappe.get_doc("Material Request", name)
				notify_requisition_released(mr, stock_entry=doc.name)
			except Exception:
				frappe.log_error(title="SIMS Notify Released", message=frappe.get_traceback())


def on_cancel_stock_entry(doc, method=None):
	if doc.purpose != "Material Issue":
		return
	mr_names = set()
	if doc.get("custom_sims_requisition"):
		mr_names.add(doc.custom_sims_requisition)
	for row in doc.items:
		if row.material_request:
			mr_names.add(row.material_request)
	for name in mr_names:
		if frappe.db.exists("Material Request", name):
			frappe.db.set_value("Material Request", name, {
				"custom_sims_status": "Ready for Withdrawal",
				"custom_stock_entry": "",
			}, update_modified=False)
