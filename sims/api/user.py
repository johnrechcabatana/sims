import frappe

from sims.install import SIMS_ROLES


def sync_sims_module_profile(doc, method=None):
	"""Keep Module Profile aligned with SIMS Role Profile on the User."""
	role_profile = doc.get("role_profile_name")
	if role_profile in SIMS_ROLES and frappe.db.exists("Module Profile", role_profile):
		doc.module_profile = role_profile
