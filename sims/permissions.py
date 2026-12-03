import frappe


PRIVILEGED = {
	"System Manager",
	"Administrator",
	"SIMS Admin",
	"Supply Group Operator",
	"Commander User",
}


def _roles():
	return set(frappe.get_roles())


def get_material_request_permission_query_conditions(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return None
	roles = set(frappe.get_roles(user))
	if roles & PRIVILEGED:
		return None
	if "SIMS Client" in roles:
		return f"`tabMaterial Request`.owner = {frappe.db.escape(user)}"
	return "1=0"


def material_request_has_permission(doc, user=None, permission_type=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	roles = set(frappe.get_roles(user))
	if roles & PRIVILEGED:
		return True
	if "SIMS Client" in roles:
		if permission_type in (None, "read", "write", "create", "submit", "print", "report", "export"):
			return doc.owner == user or doc.is_new()
		return False
	return False
