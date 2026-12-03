"""Simple CSV item import for Supply Group operators.

Item ID is always system-generated as YYYY.MM.DD.###### (not free-text SKU).
"""

from __future__ import annotations

import csv
import io
from typing import Any

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt

from sims.utils import get_settings, is_sims_item_code, next_sims_item_code

ALLOWED_ROLES = {
	"Supply Group Operator",
	"SIMS Admin",
	"System Manager",
	"Administrator",
}

TEMPLATE_COLUMNS = [
	"item_name",
	"item_group",
	"stock_uom",
	"description",
	"valuation_rate",
	"custom_part_number",
	"custom_condition",
	"custom_source",
	"custom_minimum_stock",
	"opening_qty",
	"warehouse",
]

CONDITION_OPTIONS = {"", "New", "Used", "Serviceable", "Non-Serviceable", "Expired"}
SOURCE_OPTIONS = {"", "Local", "Foreign"}

SAMPLE_ROWS = [
	{
		"item_name": "Bond Paper A4 80gsm",
		"item_group": "Products",
		"stock_uom": "Nos",
		"description": "Bond Paper A4 80gsm",
		"valuation_rate": "250",
		"custom_part_number": "FSN-7510-001",
		"custom_condition": "New",
		"custom_source": "Local",
		"custom_minimum_stock": "10",
		"opening_qty": "100",
		"warehouse": "",
	},
	{
		"item_name": "Expanding Folder Legal",
		"item_group": "Products",
		"stock_uom": "Nos",
		"description": "Expanding Folder Legal",
		"valuation_rate": "85",
		"custom_part_number": "FSN-7530-010",
		"custom_condition": "New",
		"custom_source": "Local",
		"custom_minimum_stock": "5",
		"opening_qty": "0",
		"warehouse": "",
	},
]


def _assert_can_import():
	roles = set(frappe.get_roles())
	if not roles.intersection(ALLOWED_ROLES):
		frappe.throw(_("Only Supply Group Operator can import items."), frappe.PermissionError)
	if not frappe.has_permission("Item", "create"):
		frappe.throw(_("You do not have permission to create Items."), frappe.PermissionError)


def _default_item_group() -> str:
	for name in ("Products", "All Item Groups"):
		if frappe.db.exists("Item Group", name):
			return name
	parent = "All Item Groups" if frappe.db.exists("Item Group", "All Item Groups") else None
	doc = frappe.get_doc(
		{
			"doctype": "Item Group",
			"item_group_name": "Products",
			"parent_item_group": parent,
			"is_group": 0,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _ensure_uom(uom: str) -> str:
	uom = (uom or "Nos").strip() or "Nos"
	if not frappe.db.exists("UOM", uom):
		frappe.get_doc({"doctype": "UOM", "uom_name": uom}).insert(ignore_permissions=True)
	return uom


def _ensure_item_group(name: str) -> str:
	name = (name or "").strip() or _default_item_group()
	if frappe.db.exists("Item Group", name):
		return name
	parent = "All Item Groups" if frappe.db.exists("Item Group", "All Item Groups") else None
	doc = frappe.get_doc(
		{
			"doctype": "Item Group",
			"item_group_name": name,
			"parent_item_group": parent,
			"is_group": 0,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _normalize_header(value: str) -> str:
	return cstr(value).strip().lower().replace(" ", "_").replace("-", "_")


HEADER_ALIASES = {
	# Optional: only used for update match if already YYYY.MM.DD.######
	"item_code": {"item_code", "id", "item_id"},
	"item_name": {"item_name", "name", "nomenclature", "description_name", "part_name"},
	"item_group": {"item_group", "group", "category"},
	"stock_uom": {"stock_uom", "uom", "unit"},
	"description": {"description", "item_description"},
	"valuation_rate": {"valuation_rate", "unit_price", "unit_value", "price", "rate"},
	"custom_part_number": {
		"custom_part_number",
		"part_number",
		"fsn",
		"nsn",
		"fsn_nsn",
		"assigned_code",
		"sku",  # old SKU text goes to FSN/part number, not Item ID
		"legacy_sku",
	},
	"custom_condition": {"custom_condition", "condition", "shelf_life"},
	"custom_source": {"custom_source", "source"},
	"custom_minimum_stock": {
		"custom_minimum_stock",
		"minimum_stock",
		"min_stock",
		"minimum_qty",
	},
	"opening_qty": {"opening_qty", "qty", "quantity", "opening_stock"},
	"warehouse": {"warehouse", "default_warehouse", "store"},
}


def _map_headers(fieldnames: list[str]) -> dict[str, str]:
	mapping = {}
	normalized = {_normalize_header(h): h for h in (fieldnames or []) if h is not None}
	for canonical, aliases in HEADER_ALIASES.items():
		for alias in aliases:
			if alias in normalized:
				mapping[canonical] = normalized[alias]
				break
	return mapping


def _row_get(row: dict, mapping: dict[str, str], key: str, default: str = "") -> str:
	raw_key = mapping.get(key)
	if not raw_key:
		return default
	return cstr(row.get(raw_key, default)).strip()


def _find_item_name(item_code: str) -> str | None:
	if not item_code:
		return None
	if frappe.db.exists("Item", item_code):
		return item_code
	return frappe.db.get_value("Item", {"item_code": item_code}, "name")


def _find_by_part_number(part_number: str) -> str | None:
	part_number = cstr(part_number).strip()
	if not part_number:
		return None
	return frappe.db.get_value("Item", {"custom_part_number": part_number}, "name")


def _parse_csv_text(content: str) -> tuple[list[dict[str, Any]], list[str]]:
	text = content.lstrip("\ufeff")
	reader = csv.DictReader(io.StringIO(text))
	if not reader.fieldnames:
		frappe.throw(_("CSV has no header row."))
	mapping = _map_headers(list(reader.fieldnames))
	if "item_name" not in mapping:
		frappe.throw(_("CSV must include an item_name column."))

	rows = []
	errors = []
	for idx, raw in enumerate(reader, start=2):
		if not any(cstr(v).strip() for v in (raw or {}).values()):
			continue
		item_name = _row_get(raw, mapping, "item_name")
		if not item_name:
			errors.append(_("Row {0}: item_name is required.").format(idx))
			continue

		condition = _row_get(raw, mapping, "custom_condition")
		source = _row_get(raw, mapping, "custom_source")
		if condition and condition not in CONDITION_OPTIONS:
			errors.append(
				_("Row {0}: invalid condition '{1}'. Use: New, Used, Serviceable, Non-Serviceable, Expired.").format(
					idx, condition
				)
			)
			continue
		if source and source not in SOURCE_OPTIONS:
			errors.append(_("Row {0}: invalid source '{1}'. Use: Local or Foreign.").format(idx, source))
			continue

		raw_code = _row_get(raw, mapping, "item_code")
		part_number = _row_get(raw, mapping, "custom_part_number")

		# Free-text SKU in item_code column is NOT used as ID — move to part number
		matched_name = None
		if is_sims_item_code(raw_code):
			matched_name = _find_item_name(raw_code)
		elif raw_code and not part_number:
			part_number = raw_code

		if not matched_name and part_number:
			matched_name = _find_by_part_number(part_number)

		rows.append(
			{
				"line": idx,
				"item_code": matched_name or "",  # existing id if updating; blank = new auto id
				"item_name": item_name,
				"item_group": _row_get(raw, mapping, "item_group") or _default_item_group(),
				"stock_uom": _row_get(raw, mapping, "stock_uom") or "Nos",
				"description": _row_get(raw, mapping, "description") or item_name,
				"valuation_rate": flt(_row_get(raw, mapping, "valuation_rate") or 0),
				"custom_part_number": part_number,
				"custom_condition": condition,
				"custom_source": source,
				"custom_minimum_stock": flt(_row_get(raw, mapping, "custom_minimum_stock") or 0),
				"opening_qty": flt(_row_get(raw, mapping, "opening_qty") or 0),
				"warehouse": _row_get(raw, mapping, "warehouse"),
				"exists": bool(matched_name),
			}
		)
	return rows, errors


def _force_item_code_naming():
	prev_default = frappe.db.get_default("item_naming_by")
	prev_stock = frappe.db.get_single_value("Stock Settings", "item_naming_by")
	frappe.db.set_default("item_naming_by", "Item Code")
	try:
		frappe.db.set_single_value("Stock Settings", "item_naming_by", "Item Code", update_modified=False)
	except Exception:
		frappe.db.set_value("Stock Settings", "Stock Settings", "item_naming_by", "Item Code", update_modified=False)
	return prev_default, prev_stock


def _restore_item_naming(prev_default, prev_stock):
	# Keep Item Code naming for SIMS; only restore if caller wants (we now prefer permanent Item Code)
	# Still restore to avoid surprising other apps mid-request if install hasn't run yet.
	if prev_default:
		frappe.db.set_default("item_naming_by", prev_default)
	if prev_stock:
		try:
			frappe.db.set_single_value("Stock Settings", "item_naming_by", prev_stock, update_modified=False)
		except Exception:
			frappe.db.set_value("Stock Settings", "Stock Settings", "item_naming_by", prev_stock, update_modified=False)


def _create_or_update_item(row: dict, update_existing: bool) -> tuple[str, str]:
	"""Returns (action, item_code). action in created|updated|skipped."""
	existing_name = row.get("item_code") or None
	if existing_name and not update_existing:
		return "skipped", existing_name

	item_group = _ensure_item_group(row["item_group"])
	stock_uom = _ensure_uom(row["stock_uom"])

	values = {
		"item_name": row["item_name"],
		"item_group": item_group,
		"stock_uom": stock_uom,
		"description": row["description"],
		"valuation_rate": row["valuation_rate"],
		"standard_rate": row["valuation_rate"],
		"is_stock_item": 1,
		"include_item_in_manufacturing": 0,
		"custom_part_number": row["custom_part_number"] or None,
		"custom_condition": row["custom_condition"] or None,
		"custom_source": row["custom_source"] or None,
		"custom_minimum_stock": row["custom_minimum_stock"],
	}

	if existing_name and update_existing:
		doc = frappe.get_doc("Item", existing_name)
		doc.update(values)
		doc.flags.ignore_permissions = True
		doc.save(ignore_permissions=True)
		return "updated", doc.name

	# Always generate YYYY.MM.DD.###### — never use free-text SKU as ID
	item_code = next_sims_item_code()
	doc = frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": item_code,
			"naming_series": "",
			**values,
		}
	)
	doc.flags.ignore_permissions = True
	frappe.flags.ignore_permissions = True
	try:
		# Skip before_naming double-assign by already providing valid code
		doc.insert(ignore_permissions=True)
	finally:
		frappe.flags.ignore_permissions = False

	if not is_sims_item_code(doc.name):
		frappe.throw(
			_("Item was saved as {0}; expected YYYY.MM.DD.###### format.").format(doc.name)
		)
	return "created", doc.name


def _post_opening_stock(item_code: str, qty: float, warehouse: str | None, rate: float) -> str | None:
	if qty <= 0:
		return None
	wh = (warehouse or "").strip()
	if not wh:
		settings = get_settings()
		wh = cstr(getattr(settings, "default_warehouse", None) or "").strip()
	if not wh:
		frappe.throw(
			_("Opening qty set for {0} but no warehouse provided and SIMS Settings has no Default Warehouse.").format(
				item_code
			)
		)
	if not frappe.db.exists("Warehouse", wh):
		frappe.throw(_("Warehouse '{0}' not found for item {1}.").format(wh, item_code))

	company = frappe.db.get_value("Warehouse", wh, "company") or frappe.defaults.get_user_default("Company")
	if not company:
		company = frappe.db.get_single_value("Global Defaults", "default_company")
	if not company:
		frappe.throw(_("No Company found to post opening stock."))

	se = frappe.get_doc(
		{
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Receipt",
			"purpose": "Material Receipt",
			"company": company,
			"items": [
				{
					"item_code": item_code,
					"qty": qty,
					"t_warehouse": wh,
					"uom": frappe.db.get_value("Item", item_code, "stock_uom"),
					"conversion_factor": 1,
					"basic_rate": rate or flt(frappe.db.get_value("Item", item_code, "valuation_rate")),
					"allow_zero_valuation_rate": 1 if not rate else 0,
				}
			],
		}
	)
	se.insert(ignore_permissions=True)
	se.submit()
	return se.name


@frappe.whitelist()
def download_template():
	"""Return CSV template content for browser download."""
	_assert_can_import()
	buf = io.StringIO()
	writer = csv.DictWriter(buf, fieldnames=TEMPLATE_COLUMNS)
	writer.writeheader()
	for row in SAMPLE_ROWS:
		writer.writerow(row)
	# Help row as comment-like second sheet isn't possible in CSV; prepend note via filename
	return {
		"filename": "sims_item_import_template.csv",
		"content": buf.getvalue(),
		"note": _("Item ID is auto-generated as YYYY.MM.DD.######. Do not put SKU text as Item ID — use custom_part_number for FSN/NSN."),
	}


@frappe.whitelist()
def preview_import(content: str | None = None, file_url: str | None = None):
	"""Parse uploaded CSV and return preview rows + errors (no writes)."""
	_assert_can_import()
	text = _load_content(content, file_url)
	rows, errors = _parse_csv_text(text)
	# Preview upcoming IDs for new rows (does not consume series permanently until import)
	preview_seq = 0
	for row in rows:
		if row.get("exists"):
			row["assigned_id"] = row.get("item_code")
		else:
			preview_seq += 1
			row["assigned_id"] = _("(auto YYYY.MM.DD.###### on import)")
	return {
		"columns": TEMPLATE_COLUMNS,
		"rows": rows[:200],
		"total_rows": len(rows),
		"errors": errors[:50],
		"existing_count": sum(1 for r in rows if r.get("exists")),
		"new_count": sum(1 for r in rows if not r.get("exists")),
		"id_format": "YYYY.MM.DD.######",
	}


@frappe.whitelist()
def import_items(content: str | None = None, file_url: str | None = None, update_existing: int = 0):
	"""Create/update Items from CSV. Item IDs are YYYY.MM.DD.######."""
	_assert_can_import()
	update_existing = cint(update_existing)
	text = _load_content(content, file_url)
	rows, errors = _parse_csv_text(text)
	if errors and not rows:
		return {"ok": False, "created": [], "updated": [], "skipped": [], "stock_entries": [], "errors": errors}

	created, updated, skipped, stock_entries, row_errors = [], [], [], [], list(errors)
	prev_naming = _force_item_code_naming()
	try:
		for row in rows:
			try:
				action, code = _create_or_update_item(row, update_existing=bool(update_existing))
				if action == "created":
					created.append(code)
				elif action == "updated":
					updated.append(code)
				else:
					skipped.append(code)
					continue

				if row.get("opening_qty"):
					se_name = _post_opening_stock(
						code,
						flt(row["opening_qty"]),
						row.get("warehouse"),
						flt(row.get("valuation_rate") or 0),
					)
					if se_name:
						stock_entries.append({"item_code": code, "stock_entry": se_name, "qty": row["opening_qty"]})
			except Exception as e:
				msg = cstr(e) or e.__class__.__name__
				row_errors.append(
					_("Row {0} ({1}): {2}").format(row.get("line"), row.get("item_name") or row.get("item_code"), msg)
				)
				frappe.log_error(title="SIMS Item Import", message=frappe.get_traceback())
	finally:
		# Prefer permanent Item Code naming for SIMS
		try:
			from sims.api.inventory import ensure_item_naming

			ensure_item_naming()
		except Exception:
			_restore_item_naming(*prev_naming)

	frappe.db.commit()
	return {
		"ok": True,
		"created": created,
		"updated": updated,
		"skipped": skipped,
		"stock_entries": stock_entries,
		"errors": row_errors[:100],
		"summary": {
			"created": len(created),
			"updated": len(updated),
			"skipped": len(skipped),
			"stock_entries": len(stock_entries),
			"errors": len(row_errors),
		},
	}


def _load_content(content: str | None, file_url: str | None) -> str:
	if content:
		return content
	if not file_url:
		frappe.throw(_("Please upload a CSV file."))
	file_url = cstr(file_url).strip()
	file_doc = frappe.db.get_value("File", {"file_url": file_url}, ["name", "is_private"], as_dict=True)
	if not file_doc:
		file_doc = frappe.db.get_value(
			"File", {"file_name": file_url.rsplit("/", 1)[-1]}, ["name", "is_private"], as_dict=True
		)
	if file_doc:
		doc = frappe.get_doc("File", file_doc.name)
		raw = doc.get_content()
		if isinstance(raw, bytes):
			return raw.decode("utf-8-sig", errors="replace")
		return cstr(raw)
	from frappe.utils.file_manager import get_file

	_fname, raw = get_file(file_url)
	if isinstance(raw, bytes):
		return raw.decode("utf-8-sig", errors="replace")
	return cstr(raw)
