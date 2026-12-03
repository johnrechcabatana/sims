
import frappe
from sims.api.reports import inventory_balances

def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": "Item Code", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 140},
		{"label": "Item Name", "fieldname": "item_name", "fieldtype": "Data", "width": 200},
		{"label": "Item Group", "fieldname": "item_group", "fieldtype": "Link", "options": "Item Group", "width": 140},
		{"label": "Actual Qty", "fieldname": "actual_qty", "fieldtype": "Float", "width": 110},
		{"label": "Minimum Stock", "fieldname": "minimum_stock", "fieldtype": "Float", "width": 120},
		{"label": "Unit Value", "fieldname": "valuation_rate", "fieldtype": "Currency", "width": 120},
		{"label": "Stock Value", "fieldname": "stock_value", "fieldtype": "Currency", "width": 130},
		{"label": "FSN/NSN", "fieldname": "custom_part_number", "fieldtype": "Data", "width": 120},
	]
	data = inventory_balances(item_group=filters.get("item_group"))
	return columns, data
