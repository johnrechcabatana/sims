
import frappe
from frappe import _
from frappe.utils import cint, flt, now_datetime

from sims.utils import compute_validity, get_settings


def validate_material_request(doc, method=None):
	settings = get_settings()
	max_lines = cint(settings.max_requisition_lines or 40)
	if len(doc.items or []) > max_lines:
		frappe.throw(_("SIMS requisitions support a maximum of {0} item lines.").format(max_lines))

	if not doc.material_request_type:
		doc.material_request_type = "Material Issue"

	# Ensure SIMS status defaults
	if not doc.get("custom_sims_status"):
		if doc.docstatus == 0:
			doc.custom_sims_status = "Draft"
		else:
			doc.custom_sims_status = "Submitted"

	# Checkout metadata
	if not doc.get("custom_checkout_on") and doc.docstatus == 1:
		doc.custom_checkout_on = now_datetime()

	if doc.get("custom_checkout_on"):
		validity = compute_validity(doc.custom_checkout_on, settings)
		doc.custom_valid_until = validity["valid_until"]
		doc.custom_validity_status = validity["validity_status"]
		doc.custom_working_days_remaining = validity["working_days_remaining"]

	# Client defaults
	if not doc.get("custom_client"):
		user = frappe.session.user
		full_name = frappe.db.get_value("User", user, "full_name") or user
		doc.custom_client = full_name
	if not doc.get("custom_client_unit"):
		doc.custom_client_unit = frappe.db.get_value("User", frappe.session.user, "custom_department") or ""


def on_submit_material_request(doc, method=None):
	settings = get_settings()
	doc.db_set("custom_checkout_on", doc.custom_checkout_on or now_datetime(), update_modified=False)
	validity = compute_validity(doc.custom_checkout_on, settings)
	doc.db_set({
		"custom_sims_status": "Submitted",
		"custom_valid_until": validity["valid_until"],
		"custom_validity_status": validity["validity_status"],
		"custom_working_days_remaining": validity["working_days_remaining"],
	}, update_modified=False)
	# Ready for local offline processing / withdrawal prep
	doc.db_set("custom_sims_status", "Ready for Withdrawal", update_modified=False)

	# Notify Supply Group Operators of the new client request
	try:
		from sims.api.notify import notify_new_client_request

		notify_new_client_request(doc)
	except Exception:
		frappe.log_error(title="SIMS Notify Request", message=frappe.get_traceback())


def on_cancel_material_request(doc, method=None):
	doc.db_set("custom_sims_status", "Cancelled", update_modified=False)


def update_validity_statuses():
	"""Daily job: refresh validity badges and expire overdue requisitions."""
	settings = get_settings()
	rows = frappe.get_all(
		"Material Request",
		filters={
			"docstatus": 1,
			"custom_sims_status": ["in", ["Submitted", "Ready for Withdrawal"]],
		},
		fields=["name", "custom_checkout_on", "custom_sims_status"],
	)
	for row in rows:
		validity = compute_validity(row.custom_checkout_on, settings)
		values = {
			"custom_valid_until": validity["valid_until"],
			"custom_validity_status": validity["validity_status"],
			"custom_working_days_remaining": validity["working_days_remaining"],
		}
		if validity["validity_status"] == "Expired":
			values["custom_sims_status"] = "Expired"
		frappe.db.set_value("Material Request", row.name, values, update_modified=False)
	frappe.db.commit()
