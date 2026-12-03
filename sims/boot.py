import frappe


# Role Profile / Role → Workspace title (Frappe route: Workspaces / <title>)
ROLE_WORKSPACE = {
	"SIMS Client": "SIMS Client",
	"Supply Group Operator": "Supply Group",
	"Commander User": "Commander",
	"SIMS Admin": "SIMS Admin",
}


def _resolve_home_workspace():
	"""Prefer Role Profile so SIMS Admin (who may hold all roles) lands correctly."""
	user = frappe.session.user
	if not user or user in ("Guest",):
		return None

	profile = frappe.db.get_value("User", user, "role_profile_name")
	if profile in ROLE_WORKSPACE:
		return ROLE_WORKSPACE[profile]

	roles = set(frappe.get_roles(user))
	# Most privileged first
	for role in (
		"SIMS Admin",
		"Supply Group Operator",
		"Commander User",
		"SIMS Client",
	):
		if role in roles:
			return ROLE_WORKSPACE[role]
	return None


def boot_session(bootinfo=None):
	"""Send SIMS users to their workspace on login / desk load."""
	workspace = None
	try:
		workspace = _resolve_home_workspace()
	except Exception:
		return

	if not workspace:
		return

	if bootinfo is not None:
		bootinfo["sims_home_workspace"] = workspace
		# Desk opens the Workspaces page; client JS selects the concrete workspace
		bootinfo["home_page"] = "Workspaces"

	frappe.local.response["home_page"] = "Workspaces"
