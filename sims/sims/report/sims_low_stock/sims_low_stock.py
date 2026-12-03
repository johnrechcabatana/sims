
import frappe
from sims.api.inventory import get_low_stock_items

def execute(filters=None):
	columns = [
		{"label": "Item Code", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 140},
		{"label": "Item Name", "fieldname": "item_name", "fieldtype": "Data", "width": 200},
		{"label": "Item Group", "fieldname": "item_group", "fieldtype": "Link", "options": "Item Group", "width": 140},
		{"label": "Actual Qty", "fieldname": "actual_qty", "fieldtype": "Float", "width": 110},
		{"label": "Minimum Stock", "fieldname": "minimum_stock", "fieldtype": "Float", "width": 120},
		{"label": "UOM", "fieldname": "stock_uom", "fieldtype": "Data", "width": 80},
		{"label": "Unit Value", "fieldname": "valuation_rate", "fieldtype": "Currency", "width": 120},
	]
	data = get_low_stock_items(500)
	return columns, data
