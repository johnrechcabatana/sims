import base64
import io
import re
from datetime import datetime, timedelta

import frappe
from frappe.utils import getdate, now_datetime, nowdate, cint, flt

# Item ID format: 2026.12.03.000001
SIMS_ITEM_CODE_RE = re.compile(r"^\d{4}\.\d{2}\.\d{2}\.\d{6}$")


def is_sims_item_code(code) -> bool:
	return bool(code and SIMS_ITEM_CODE_RE.match(str(code).strip()))


def next_sims_item_code(posting_date=None) -> str:
	"""Generate next Item ID as YYYY.MM.DD.###### (daily sequence)."""
	from frappe.model.naming import getseries

	d = getdate(posting_date or nowdate())
	prefix = d.strftime("%Y.%m.%d")
	# Series key includes trailing dot so counter is per calendar day
	seq = getseries(f"{prefix}.", 6)
	return f"{prefix}.{seq}"


def get_settings():
	if frappe.db.exists("DocType", "SIMS Settings"):
		return frappe.get_single("SIMS Settings")
	return frappe._dict(
		entity_name="Supply Group, Logistics Support Command, AFP",
		fund_cluster="01",
		itr_ptr_threshold=50000,
		validity_working_days=65,
		near_expiry_working_days=10,
		max_requisition_lines=40,
	)


def add_working_days(start_date, days):
	"""Add N working days (Mon-Fri) to a date."""
	d = getdate(start_date)
	added = 0
	while added < cint(days):
		d = d + timedelta(days=1)
		if d.weekday() < 5:
			added += 1
	return d


def working_days_between(start_date, end_date):
	start = getdate(start_date)
	end = getdate(end_date)
	if end < start:
		return 0
	days = 0
	d = start
	while d < end:
		d = d + timedelta(days=1)
		if d.weekday() < 5:
			days += 1
	return days


def compute_validity(checkout_dt=None, settings=None):
	settings = settings or get_settings()
	checkout_dt = checkout_dt or now_datetime()
	checkout_date = getdate(checkout_dt)
	valid_until = add_working_days(checkout_date, settings.validity_working_days or 65)
	today = getdate(now_datetime())
	remaining = working_days_between(today, valid_until) if today <= valid_until else 0
	near = cint(settings.near_expiry_working_days or 10)

	if today > valid_until:
		status = "Expired"
	elif remaining <= near:
		status = "Near Expiry"
	else:
		status = "Valid"
	return {
		"valid_until": valid_until,
		"validity_status": status,
		"working_days_remaining": remaining,
	}


def make_qr_data_uri(text, box_size=4, border=1):
	"""Return a data-URI PNG QR code without external HTTP APIs."""
	try:
		import qrcode
	except Exception:
		# Fallback minimal placeholder SVG
		svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80"><rect width="80" height="80" fill="#fff"/><text x="4" y="40" font-size="8">{frappe.utils.escape_html(text)[:16]}</text></svg>'
		return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()

	qr = qrcode.QRCode(version=None, box_size=box_size, border=border)
	qr.add_data(str(text))
	qr.make(fit=True)
	img = qr.make_image(fill_color="black", back_color="white")
	buf = io.BytesIO()
	img.save(buf, format="PNG")
	return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def make_barcode_data_uri(text, module_width=0.4, module_height=12):
	"""Return a data-URI PNG Code128 barcode without external HTTP APIs."""
	try:
		from barcode import Code128
		from barcode.writer import ImageWriter
	except Exception:
		svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="260" height="40"><text x="10" y="25" font-size="12">{frappe.utils.escape_html(str(text))}</text></svg>'
		return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()

	buf = io.BytesIO()
	Code128(str(text), writer=ImageWriter()).write(
		buf,
		options={
			"module_width": module_width,
			"module_height": module_height,
			"quiet_zone": 1.0,
			"write_text": False,
			"dpi": 150,
		},
	)
	return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def classify_transfer_lines(items, threshold=None):
	"""Split lines into ITR (< threshold) and PTR (> threshold). Equal goes to ITR."""
	settings = get_settings()
	threshold = flt(threshold if threshold is not None else settings.itr_ptr_threshold or 50000)
	itr, ptr = [], []
	for row in items:
		rate = flt(row.get("rate") or row.get("valuation_rate") or row.get("amount") or 0)
		# Prefer explicit unit value if present
		unit_value = flt(row.get("unit_value") or row.get("valuation_rate") or row.get("rate") or 0)
		if unit_value > threshold:
			ptr.append(row)
		else:
			itr.append(row)
	return itr, ptr


def get_item_stock_qty(item_code, warehouse=None):
	"""Qty at one warehouse, or sum across all warehouses when warehouse is blank."""
	if warehouse:
		return flt(frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty") or 0)
	return flt(
		frappe.db.sql(
			"select coalesce(sum(actual_qty), 0) from `tabBin` where item_code=%s",
			(item_code,),
		)[0][0]
		or 0
	)


def allocate_qty_from_warehouses(item_code, qty):
	"""Split qty across warehouses that have stock (largest qty first). Returns [{warehouse, qty}]."""
	qty = flt(qty)
	if qty <= 0:
		return []
	bins = frappe.db.sql(
		"""
		select warehouse, actual_qty
		from `tabBin`
		where item_code=%s and actual_qty > 0
		order by actual_qty desc, warehouse asc
		""",
		(item_code,),
		as_dict=True,
	)
	allocations = []
	remaining = qty
	for row in bins:
		if remaining <= 0:
			break
		take = min(flt(row.actual_qty), remaining)
		if take > 0:
			allocations.append({"warehouse": row.warehouse, "qty": take})
			remaining = flt(remaining - take)
	if remaining > 0.0001:
		frappe.throw(
			frappe._("Insufficient stock for {0}. Available {1}, requested {2}.").format(
				item_code, get_item_stock_qty(item_code), qty
			)
		)
	return allocations
