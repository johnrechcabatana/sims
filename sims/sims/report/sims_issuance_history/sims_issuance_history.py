
import frappe
from sims.api.reports import issuance_history

def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": "Stock Entry", "fieldname": "name", "fieldtype": "Link", "options": "Stock Entry", "width": 150},
		{"label": "Date", "fieldname": "posting_date", "fieldtype": "Date", "width": 100},
		{"label": "Requisition", "fieldname": "custom_sims_requisition", "fieldtype": "Link", "options": "Material Request", "width": 150},
		{"label": "Client", "fieldname": "custom_client", "fieldtype": "Data", "width": 140},
		{"label": "Item", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 130},
		{"label": "Item Name", "fieldname": "item_name", "fieldtype": "Data", "width": 180},
		{"label": "Qty", "fieldname": "qty", "fieldtype": "Float", "width": 90},
		{"label": "Warehouse", "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 140},
		{"label": "Amount", "fieldname": "amount", "fieldtype": "Currency", "width": 120},
	]
	data = issuance_history(from_date=filters.get("from_date"), to_date=filters.get("to_date"))
	return columns, data
