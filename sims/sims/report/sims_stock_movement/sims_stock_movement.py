
import frappe
from sims.api.reports import stock_movement

def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": "Date", "fieldname": "posting_date", "fieldtype": "Date", "width": 100},
		{"label": "Item", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 140},
		{"label": "Warehouse", "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 140},
		{"label": "Qty", "fieldname": "actual_qty", "fieldtype": "Float", "width": 100},
		{"label": "After Qty", "fieldname": "qty_after_transaction", "fieldtype": "Float", "width": 100},
		{"label": "Voucher Type", "fieldname": "voucher_type", "fieldtype": "Data", "width": 120},
		{"label": "Voucher", "fieldname": "voucher_no", "fieldtype": "Dynamic Link", "options": "voucher_type", "width": 160},
	]
	data = stock_movement(from_date=filters.get("from_date"), to_date=filters.get("to_date"), item_code=filters.get("item_code"))
	return columns, data
