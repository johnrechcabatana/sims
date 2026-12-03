
import frappe
from frappe.utils import cint, getdate


@frappe.whitelist()
def inventory_balances(item_group=None, limit=500):
	limit = min(cint(limit) or 500, 2000)
	conditions = ["i.disabled = 0", "i.is_stock_item = 1"]
	values = {}
	if item_group:
		conditions.append("i.item_group = %(item_group)s")
		values["item_group"] = item_group
	values["limit"] = limit
	return frappe.db.sql(
		f"""
		select
			i.item_code,
			i.item_name,
			i.item_group,
			i.stock_uom,
			i.valuation_rate,
			i.custom_part_number,
			i.custom_minimum_stock as minimum_stock,
			coalesce(sum(b.actual_qty), 0) as actual_qty,
			coalesce(sum(b.actual_qty * b.valuation_rate), 0) as stock_value
		from `tabItem` i
		left join `tabBin` b on b.item_code = i.name
		where {" and ".join(conditions)}
		group by i.name
		order by i.item_name
		limit %(limit)s
		""",
		values,
		as_dict=True,
	)


@frappe.whitelist()
def stock_movement(from_date=None, to_date=None, item_code=None, limit=500):
	limit = min(cint(limit) or 500, 2000)
	conditions = ["1=1"]
	values = {"limit": limit}
	if from_date:
		conditions.append("sle.posting_date >= %(from_date)s")
		values["from_date"] = getdate(from_date)
	if to_date:
		conditions.append("sle.posting_date <= %(to_date)s")
		values["to_date"] = getdate(to_date)
	if item_code:
		conditions.append("sle.item_code = %(item_code)s")
		values["item_code"] = item_code
	return frappe.db.sql(
		f"""
		select
			sle.posting_date,
			sle.item_code,
			sle.warehouse,
			sle.actual_qty,
			sle.qty_after_transaction,
			sle.voucher_type,
			sle.voucher_no,
			sle.valuation_rate
		from `tabStock Ledger Entry` sle
		where {" and ".join(conditions)}
		order by sle.posting_date desc, sle.creation desc
		limit %(limit)s
		""",
		values,
		as_dict=True,
	)


@frappe.whitelist()
def issuance_history(from_date=None, to_date=None, limit=500):
	limit = min(cint(limit) or 500, 2000)
	filters = {"docstatus": 1, "purpose": "Material Issue"}
	if from_date:
		filters["posting_date"] = [">=", getdate(from_date)]
	# get_all can't easily do range on same field twice; use sql
	conditions = ["se.docstatus = 1", "se.purpose = 'Material Issue'"]
	values = {"limit": limit}
	if from_date:
		conditions.append("se.posting_date >= %(from_date)s")
		values["from_date"] = getdate(from_date)
	if to_date:
		conditions.append("se.posting_date <= %(to_date)s")
		values["to_date"] = getdate(to_date)
	return frappe.db.sql(
		f"""
		select
			se.name,
			se.posting_date,
			se.custom_sims_requisition,
			se.custom_client,
			sei.item_code,
			sei.item_name,
			sei.qty,
			sei.uom,
			sei.s_warehouse as warehouse,
			sei.basic_rate,
			sei.amount
		from `tabStock Entry` se
		inner join `tabStock Entry Detail` sei on sei.parent = se.name
		where {" and ".join(conditions)}
		order by se.posting_date desc, se.creation desc
		limit %(limit)s
		""",
		values,
		as_dict=True,
	)
