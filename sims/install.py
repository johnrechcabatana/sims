import frappe
from frappe.permissions import add_permission, update_permission_property


SIMS_ROLES = [
	"SIMS Client",
	"Supply Group Operator",
	"Commander User",
	"SIMS Admin",
]


# doctype -> role -> permission flags
# keys: read, write, create, delete, submit, cancel, amend, print, email, report, import, export, share
PERM_MATRIX = {
	"Material Request": {
		"SIMS Client": dict(read=1, write=1, create=1, delete=0, submit=1, cancel=0, amend=0, print=1, email=0, report=1, export=1),
		"Supply Group Operator": dict(read=1, write=1, create=1, delete=0, submit=1, cancel=0, amend=0, print=1, email=0, report=1, export=1),
		"Commander User": dict(read=1, write=0, create=0, delete=0, submit=0, cancel=0, amend=0, print=1, email=0, report=1, export=1),
		"SIMS Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1, amend=1, print=1, email=1, report=1, export=1),
	},
	"Stock Entry": {
		"SIMS Client": dict(read=1, write=0, create=0, delete=0, submit=0, cancel=0, amend=0, print=1, email=0, report=1, export=1),
		"Supply Group Operator": dict(read=1, write=1, create=1, delete=0, submit=1, cancel=1, amend=0, print=1, email=0, report=1, export=1),
		"Commander User": dict(read=1, write=0, create=0, delete=0, submit=0, cancel=0, amend=0, print=1, email=0, report=1, export=1),
		"SIMS Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1, amend=1, print=1, email=1, report=1, export=1),
	},
	"Item": {
		"SIMS Client": dict(read=1, write=0, create=0, delete=0, submit=0, cancel=0, amend=0, print=1, email=0, report=1, export=1),
		"Supply Group Operator": dict(read=1, write=1, create=1, delete=0, submit=0, cancel=0, amend=0, print=1, email=0, report=1, export=1, **{"import": 1}),
		"Commander User": dict(read=1, write=0, create=0, delete=0, submit=0, cancel=0, amend=0, print=1, email=0, report=1, export=1),
		"SIMS Admin": dict(read=1, write=1, create=1, delete=1, submit=0, cancel=0, amend=0, print=1, email=1, report=1, export=1, **{"import": 1}),
	},
	"Item Group": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1, write=1, create=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1, write=1, create=1, delete=1),
	},
	"Item Price": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1, write=1, create=1, delete=0),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1, write=1, create=1, delete=1),
	},
	"Price List": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1),
	},
	"UOM": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1, write=1, create=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1, write=1, create=1),
	},
	"Warehouse": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1, write=1, create=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1, write=1, create=1, delete=1),
	},
	"Bin": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1),
	},
	"Stock Ledger Entry": {
		"SIMS Client": dict(read=0),
		"Supply Group Operator": dict(read=1, report=1, export=1),
		"Commander User": dict(read=1, report=1, export=1),
		"SIMS Admin": dict(read=1, report=1, export=1),
	},
	# Required when saving/submitting Material Request / Stock Entry
	"Stock Settings": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1, write=1),
	},
	"Company": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1),
	},
	"Global Defaults": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1),
	},
	"Stock Entry Type": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1),
	},
	"Brand": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1, write=1, create=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1, write=1, create=1),
	},
	"Currency": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1),
	},
	"UOM Conversion Factor": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1),
	},
	"Print Format": {
		"SIMS Client": dict(read=1, print=1),
		"Supply Group Operator": dict(read=1, print=1),
		"Commander User": dict(read=1, print=1),
		"SIMS Admin": dict(read=1, print=1, write=1),
	},
	"Letter Head": {
		"SIMS Client": dict(read=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1),
	},
	"Batch": {
		"Supply Group Operator": dict(read=1, write=1, create=1),
		"SIMS Admin": dict(read=1, write=1, create=1),
		"Commander User": dict(read=1),
	},
	"Serial No": {
		"Supply Group Operator": dict(read=1, write=1, create=1),
		"SIMS Admin": dict(read=1, write=1, create=1),
		"Commander User": dict(read=1),
	},
	"Notification Log": {
		"SIMS Client": dict(read=1, write=1),
		"Supply Group Operator": dict(read=1, write=1),
		"Commander User": dict(read=1, write=1),
		"SIMS Admin": dict(read=1, write=1),
	},
	"User": {
		# Own-profile access so each role can open My Settings → Change Password
		"SIMS Client": dict(read=1, write=1, create=0, delete=0),
		"Supply Group Operator": dict(read=1, write=1, create=0, delete=0),
		"Commander User": dict(read=1, write=1, create=0, delete=0),
		"SIMS Admin": dict(read=1, write=1, create=1, delete=0, export=1, report=1),
	},
	"Role": {
		"SIMS Admin": dict(read=1),
	},
	"Activity Log": {
		"SIMS Admin": dict(read=1, report=1, export=1),
		"Commander User": dict(read=1, report=1),
		"Supply Group Operator": dict(read=1, report=1),
	},
	"SIMS Settings": {
		"SIMS Admin": dict(read=1, write=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Client": dict(read=1),
	},
	"SIMS Signatory": {
		"SIMS Admin": dict(read=1, write=1, create=1, delete=1, export=1),
		"Supply Group Operator": dict(read=1),
		"Commander User": dict(read=1),
		"SIMS Client": dict(read=1),
	},
	"File": {
		"SIMS Client": dict(read=1, write=1, create=1),
		"Supply Group Operator": dict(read=1, write=1, create=1),
		"Commander User": dict(read=1),
		"SIMS Admin": dict(read=1, write=1, create=1, delete=1),
	},
}


def after_install():
	setup_sims()


def after_migrate():
	setup_sims()


# Modules always kept for operational SIMS roles (Item / Material Request / Stock Entry live in Stock)
SIMS_BASE_MODULES = {"Sims", "Stock", "Desk"}

# Extra modules allowed per role
SIMS_ROLE_ALLOWED_MODULES = {
	"SIMS Client": set(SIMS_BASE_MODULES),
	"Supply Group Operator": set(SIMS_BASE_MODULES),
	"Commander User": set(SIMS_BASE_MODULES),
	"SIMS Admin": set(SIMS_BASE_MODULES) | {"Core", "Setup", "Custom", "Workflow", "Printing"},
}

# Old OJ4/SAO/local dashboards left over from prior SIMS builds
LEGACY_WORKSPACES_TO_HIDE = [
	"Client Dashboard",
	"J4 Dashboard",
	"SAO Dashboard",
	"SG Dashboard",
	"Commander Dashboard",
	"Welcome Workspace",
]


def setup_sims():
	from frappe.modules.utils import sync_customizations
	sync_customizations('sims')
	ensure_roles()
	ensure_role_profiles()
	ensure_module_profiles()
	ensure_dashboard_charts()
	ensure_workspaces()
	ensure_workspace_visibility()
	ensure_permissions()
	ensure_user_form_permissions()
	ensure_settings()
	ensure_property_setters()
	from sims.api.inventory import ensure_item_naming

	ensure_item_naming()
	sync_module_profiles_to_users()
	frappe.clear_cache()


def ensure_roles():
	for role in SIMS_ROLES:
		if not frappe.db.exists("Role", role):
			doc = frappe.get_doc({
				"doctype": "Role",
				"role_name": role,
				"desk_access": 1,
				"is_custom": 1,
			})
			doc.insert(ignore_permissions=True)
			frappe.db.commit()


def ensure_role_profiles():
	"""Create a Role Profile with the same name as each SIMS role.

	SIMS Admin profile includes every SIMS role so admin can open all SIMS workspaces/pages.
	"""
	role_map = {
		"SIMS Client": ["SIMS Client"],
		"Supply Group Operator": ["Supply Group Operator"],
		"Commander User": ["Commander User"],
		"SIMS Admin": ["SIMS Admin"],
	}
	for profile_name, roles in role_map.items():
		wanted = set(roles)
		if frappe.db.exists("Role Profile", profile_name):
			profile = frappe.get_doc("Role Profile", profile_name)
			existing = {row.role for row in profile.roles}
			changed = False
			for role in wanted - existing:
				profile.append("roles", {"role": role})
				changed = True
			# Keep profile roles exactly as wanted
			if existing != wanted:
				profile.set("roles", [])
				for role in roles:
					profile.append("roles", {"role": role})
				changed = True
			if changed:
				profile.save(ignore_permissions=True)
				frappe.db.commit()
			continue

		profile = frappe.get_doc({
			"doctype": "Role Profile",
			"role_profile": profile_name,
			"roles": [{"role": r} for r in roles],
		})
		profile.insert(ignore_permissions=True)
		frappe.db.commit()


def _all_module_names():
	return set(frappe.get_all("Module Def", pluck="name"))


def ensure_module_profiles():
	"""Create Module Profiles (same names as roles) that block non-SIMS modules."""
	all_modules = _all_module_names()
	for role, allowed in SIMS_ROLE_ALLOWED_MODULES.items():
		blocked = sorted(m for m in all_modules if m not in allowed)
		if frappe.db.exists("Module Profile", role):
			doc = frappe.get_doc("Module Profile", role)
		else:
			doc = frappe.get_doc({
				"doctype": "Module Profile",
				"module_profile_name": role,
			})

		doc.set("block_modules", [])
		for module in blocked:
			doc.append("block_modules", {"module": module})

		if doc.is_new():
			doc.insert(ignore_permissions=True)
		else:
			doc.save(ignore_permissions=True)
		frappe.db.commit()


def ensure_workspace_visibility():
	"""Hide legacy dashboards and lock open ERPNext workspaces away from SIMS-only roles."""
	# 1) Hide leftover OJ4/SAO/old dashboards
	for name in LEGACY_WORKSPACES_TO_HIDE:
		if frappe.db.exists("Workspace", name):
			frappe.db.set_value("Workspace", name, "is_hidden", 1, update_modified=False)

	# 2) Any public, non-SIMS workspace with no roles is visible to everyone.
	#    Restrict those to System Manager (+ common ERP roles where useful) so
	#    SIMS Client / SG / Commander do not see Accounting, Settings, etc.
	sims_ws = set(frappe.get_all("Workspace", filters={"module": "Sims"}, pluck="name"))
	conditions = [
		"w.public = 1",
		"ifnull(w.is_hidden, 0) = 0",
		"""not exists (
			select 1 from `tabHas Role` hr
			where hr.parent = w.name and hr.parenttype = 'Workspace'
		)""",
	]
	values = []
	if sims_ws:
		conditions.append("w.name not in ({})".format(", ".join(["%s"] * len(sims_ws))))
		values.extend(list(sims_ws))

	open_workspaces = frappe.db.sql(
		"select w.name from `tabWorkspace` w where " + " and ".join(conditions),
		tuple(values),
		as_dict=True,
	)

	default_guard_roles = ["System Manager"]
	for row in open_workspaces:
		doc = frappe.get_doc("Workspace", row.name)
		# Keep ERPNext functional roles if the workspace module suggests them
		roles = list(default_guard_roles)
		module = (doc.module or "").strip()
		module_role_map = {
			"Accounts": "Accounts Manager",
			"Buying": "Purchase Manager",
			"Selling": "Sales Manager",
			"Stock": "Stock Manager",
			"HR": "HR Manager",
			"Projects": "Projects Manager",
			"Manufacturing": "Manufacturing Manager",
			"CRM": "Sales Manager",
			"Support": "Support Team",
			"Website": "Website Manager",
			"Assets": "Accounts Manager",
			"Loan Management": "Loan Manager",
			"Quality Management": "Quality Manager",
		}
		extra = module_role_map.get(module)
		if extra and frappe.db.exists("Role", extra):
			roles.append(extra)

		doc.set("roles", [])
		for role in roles:
			if frappe.db.exists("Role", role):
				doc.append("roles", {"role": role})
		doc.flags.ignore_links = True
		doc.flags.ignore_validate = True
		doc.save(ignore_permissions=True)

	frappe.db.commit()


def sync_module_profiles_to_users():
	"""Apply matching Module Profile for users with a SIMS Role Profile or SIMS role."""
	# 1) Role Profile driven
	users = frappe.get_all(
		"User",
		filters={"role_profile_name": ["in", SIMS_ROLES], "enabled": 1},
		fields=["name", "role_profile_name", "module_profile"],
	)
	for user in users:
		if user.module_profile != user.role_profile_name and frappe.db.exists(
			"Module Profile", user.role_profile_name
		):
			frappe.db.set_value(
				"User",
				user.name,
				"module_profile",
				user.role_profile_name,
				update_modified=False,
			)

	# 2) Role-only users (no Role Profile): pick the first matching SIMS role
	for role in SIMS_ROLES:
		if not frappe.db.exists("Module Profile", role):
			continue
		names = frappe.db.sql(
			"""
			select u.name
			from `tabUser` u
			inner join `tabHas Role` hr on hr.parent = u.name and hr.parenttype = 'User'
			where u.enabled = 1
				and hr.role = %s
				and ifnull(u.module_profile, '') = ''
				and u.name not in ('Administrator', 'Guest')
			""",
			(role,),
		)
		for (name,) in names:
			frappe.db.set_value("User", name, "module_profile", role, update_modified=False)
			# also set role profile if empty
			if not frappe.db.get_value("User", name, "role_profile_name"):
				frappe.db.set_value("User", name, "role_profile_name", role, update_modified=False)

	frappe.db.commit()


def ensure_workspaces():
	"""Sync SIMS workspaces from app JSON fixtures into the site."""
	import json
	from pathlib import Path

	ws_root = Path(frappe.get_app_path("sims")) / "sims" / "workspace"
	if not ws_root.exists():
		return

	for folder in ws_root.iterdir():
		if not folder.is_dir():
			continue
		json_path = folder / f"{folder.name}.json"
		if not json_path.exists():
			continue
		data = json.loads(json_path.read_text())
		name = data.get("name")
		if not name:
			continue
		if frappe.db.exists("Workspace", name):
			doc = frappe.get_doc("Workspace", name)
		else:
			doc = frappe.new_doc("Workspace")
			doc.name = name

		for field in ("title", "label", "module", "icon", "content", "public", "is_hidden", "sequence_id", "parent_page"):
			if field in data:
				doc.set(field, data.get(field))
		doc.public = 1
		doc.module = "Sims"
		doc.for_user = ""

		doc.set("roles", [])
		for row in data.get("roles") or []:
			doc.append("roles", row if isinstance(row, dict) else {"role": row})

		doc.set("shortcuts", [])
		for row in data.get("shortcuts") or []:
			doc.append("shortcuts", row)

		doc.set("links", [])
		for row in data.get("links") or []:
			doc.append("links", row)

		doc.set("charts", [])
		for row in data.get("charts") or []:
			doc.append("charts", row)

		doc.set("number_cards", [])
		for row in data.get("number_cards") or []:
			doc.append("number_cards", row)

		doc.flags.ignore_links = True
		doc.flags.ignore_validate = True
		if doc.is_new():
			doc.insert(ignore_permissions=True)
		else:
			doc.save(ignore_permissions=True)
	frappe.db.commit()



def ensure_dashboard_charts():
	"""Sync SIMS Dashboard Charts from app fixtures."""
	import json
	from pathlib import Path

	root = Path(frappe.get_app_path("sims")) / "sims" / "dashboard_chart"
	if not root.exists():
		return
	for folder in root.iterdir():
		if not folder.is_dir():
			continue
		path = folder / f"{folder.name}.json"
		if not path.exists():
			continue
		data = json.loads(path.read_text())
		name = data.get("name") or data.get("chart_name")
		if not name:
			continue
		if frappe.db.exists("Dashboard Chart", name):
			doc = frappe.get_doc("Dashboard Chart", name)
			for k, v in data.items():
				if k in ("doctype", "name", "creation", "owner"):
					continue
				doc.set(k, v)
			doc.save(ignore_permissions=True)
		else:
			frappe.get_doc(data).insert(ignore_permissions=True)
	frappe.db.commit()



def ensure_user_form_permissions():
	"""Make Role Profile / Module Profile usable for SIMS Admin on User form."""
	from frappe.permissions import add_permission, update_permission_property

	# Standard User fields role_profile_name & roles use permlevel 1 in Frappe
	try:
		add_permission("User", "SIMS Admin", 1)
	except Exception:
		pass
	for key, value in dict(read=1, write=1, create=0, delete=0, export=0, report=0, share=0).items():
		try:
			update_permission_property("User", "SIMS Admin", 1, key, value)
		except Exception:
			pass

	# Also keep Role Profile / Module Profile doctypes readable
	for dt in ("Role Profile", "Module Profile"):
		if not frappe.db.exists("DocType", dt):
			continue
		try:
			add_permission(dt, "SIMS Admin", 0)
			update_permission_property(dt, "SIMS Admin", 0, "read", 1)
			update_permission_property(dt, "SIMS Admin", 0, "write", 1)
			update_permission_property(dt, "SIMS Admin", 0, "create", 1)
		except Exception:
			pass


def ensure_permissions():
	for doctype, role_map in PERM_MATRIX.items():
		if not frappe.db.exists("DocType", doctype):
			continue
		for role, flags in role_map.items():
			_apply_perm(doctype, role, flags)


def _apply_perm(doctype, role, flags):
	"""Idempotently ensure DocPerm-like Custom DocPerm via add_permission helpers."""
	try:
		add_permission(doctype, role, 0)
	except Exception:
		pass

	for key, value in flags.items():
		try:
			update_permission_property(doctype, role, 0, key, value)
		except Exception:
			# Fallback: direct Custom DocPerm / DocPerm update
			_set_perm_row(doctype, role, key, value)


def _set_perm_row(doctype, role, key, value):
	# Prefer Custom DocPerm when present
	name = frappe.db.get_value(
		"Custom DocPerm",
		{"parent": doctype, "role": role, "permlevel": 0},
		"name",
	)
	if name:
		frappe.db.set_value("Custom DocPerm", name, key, value)
		return

	# Ensure a Custom DocPerm exists
	if frappe.db.exists("DocType", "Custom DocPerm"):
		row = frappe.get_doc({
			"doctype": "Custom DocPerm",
			"parent": doctype,
			"parenttype": "DocType",
			"parentfield": "permissions",
			"role": role,
			"permlevel": 0,
			key: value,
			"read": 1 if key != "read" else value,
		})
		# set common defaults from flags via caller already; insert minimal
		try:
			row.insert(ignore_permissions=True)
		except Exception:
			pass


def ensure_settings():
	if not frappe.db.exists("DocType", "SIMS Settings"):
		return
	if not frappe.db.exists("SIMS Settings", "SIMS Settings"):
		doc = frappe.get_doc({
			"doctype": "SIMS Settings",
			"entity_name": "Supply Group, Logistics Support Command, AFP",
			"fund_cluster": "01",
			"itr_ptr_threshold": 50000,
			"validity_working_days": 65,
			"near_expiry_working_days": 10,
			"max_requisition_lines": 40,
		})
		doc.insert(ignore_permissions=True)
		frappe.db.commit()
	else:
		# keep existing values; only fill blanks
		doc = frappe.get_single("SIMS Settings")
		changed = False
		defaults = {
			"entity_name": "Supply Group, Logistics Support Command, AFP",
			"fund_cluster": "01",
			"itr_ptr_threshold": 50000,
			"validity_working_days": 65,
			"near_expiry_working_days": 10,
			"max_requisition_lines": 40,
		}
		for k, v in defaults.items():
			if doc.get(k) in (None, ""):
				doc.set(k, v)
				changed = True
		if changed:
			doc.save(ignore_permissions=True)
			frappe.db.commit()


def ensure_property_setters():
	"""Material Request naming and defaults for SIMS local flow."""
	setters = [
		{
			"doctype_or_field": "DocType",
			"doc_type": "Material Request",
			"property": "autoname",
			"value": "format:{YYYY}{MM}{DD}{########}",
			"property_type": "Data",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Material Request",
			"field_name": "material_request_type",
			"property": "default",
			"value": "Material Issue",
			"property_type": "Text",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Material Request",
			"field_name": "material_request_type",
			"property": "read_only",
			"value": "1",
			"property_type": "Check",
		},
		{
			"doctype_or_field": "DocType",
			"doc_type": "Material Request",
			"property": "default_print_format",
			"value": "SIMS Requisition Attachment",
			"property_type": "Data",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "item_name",
			"property": "label",
			"value": "Nomenclature / Description / Part Name",
			"property_type": "Data",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "item_code",
			"property": "reqd",
			"value": "0",
			"property_type": "Check",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "item_code",
			"property": "read_only",
			"value": "1",
			"property_type": "Check",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "item_code",
			"property": "hidden",
			"value": "0",
			"property_type": "Check",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "item_code",
			"property": "default",
			"value": "",
			"property_type": "Text",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "item_code",
			"property": "label",
			"value": "Item ID",
			"property_type": "Data",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "item_code",
			"property": "description",
			"value": "Auto-generated as YYYY.MM.DD.###### on save. Not entered by user.",
			"property_type": "Text",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "naming_series",
			"property": "hidden",
			"value": "1",
			"property_type": "Check",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "naming_series",
			"property": "reqd",
			"value": "0",
			"property_type": "Check",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "Item",
			"field_name": "valuation_rate",
			"property": "label",
			"value": "Unit Price (Estimated Value)",
			"property_type": "Data",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "User",
			"field_name": "role_profile_name",
			"property": "permlevel",
			"value": "0",
			"property_type": "Int",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "User",
			"field_name": "role_profile_name",
			"property": "hidden",
			"value": "0",
			"property_type": "Check",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "User",
			"field_name": "module_profile",
			"property": "permlevel",
			"value": "0",
			"property_type": "Int",
		},
		{
			"doctype_or_field": "DocField",
			"doc_type": "User",
			"field_name": "module_profile",
			"property": "hidden",
			"value": "0",
			"property_type": "Check",
		},
	]

	for s in setters:
		filters = {
			"doc_type": s["doc_type"],
			"property": s["property"],
		}
		if s.get("field_name"):
			filters["field_name"] = s["field_name"]
		existing = frappe.db.exists("Property Setter", filters)
		if existing:
			frappe.db.set_value("Property Setter", existing, "value", s["value"])
			continue
		ps = frappe.get_doc({
			"doctype": "Property Setter",
			"doctype_or_field": s["doctype_or_field"],
			"doc_type": s["doc_type"],
			"field_name": s.get("field_name"),
			"property": s["property"],
			"value": s["value"],
			"property_type": s["property_type"],
			"is_system_generated": 0,
		})
		ps.insert(ignore_permissions=True)
	frappe.db.commit()
