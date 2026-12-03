"""SIMS role notifications (desk bell + optional email via Notification Log)."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cstr


SYSTEM_USERS = {"Guest", "Administrator"}


def get_enabled_users_with_role(role: str) -> list[str]:
	"""Return enabled User names that have the given role."""
	if not role:
		return []
	users = frappe.get_all(
		"Has Role",
		filters={"role": role, "parenttype": "User"},
		pluck="parent",
	)
	if not users:
		return []
	return frappe.get_all(
		"User",
		filters={"name": ["in", users], "enabled": 1, "user_type": "System User"},
		pluck="name",
	)


def _can_notify(user: str) -> bool:
	if not user or user in SYSTEM_USERS:
		return False
	if not frappe.db.exists("User", user):
		return False
	if not frappe.db.get_value("User", user, "enabled"):
		return False
	try:
		from frappe.desk.doctype.notification_settings.notification_settings import (
			is_notifications_enabled,
		)

		return bool(is_notifications_enabled(user))
	except Exception:
		return True


def notify_users(
	users: list[str] | set[str],
	subject: str,
	body: str | None = None,
	doctype: str | None = None,
	docname: str | None = None,
):
	"""Create Notification Log entries for each user (shows in desk bell)."""
	seen = set()
	subject = cstr(subject)[:140]
	body = cstr(body or subject)
	from_user = frappe.session.user if frappe.session.user not in ("Guest",) else "Administrator"

	for user in users or []:
		if user in seen or not _can_notify(user):
			continue
		# Don't notify the actor about their own action
		if user == from_user:
			continue
		seen.add(user)
		try:
			doc = frappe.get_doc(
				{
					"doctype": "Notification Log",
					"subject": subject,
					"email_content": body,
					"for_user": user,
					"type": "Alert",
					"document_type": doctype,
					"document_name": docname,
					"from_user": from_user,
				}
			)
			doc.insert(ignore_permissions=True)
		except Exception:
			frappe.log_error(title="SIMS Notify", message=frappe.get_traceback())


def notify_role(
	role: str,
	subject: str,
	body: str | None = None,
	doctype: str | None = None,
	docname: str | None = None,
):
	notify_users(get_enabled_users_with_role(role), subject, body, doctype, docname)


def notify_new_client_request(mr):
	"""Client checkout / MR submit → notify Supply Group Operators."""
	client = cstr(mr.get("custom_client") or mr.owner)
	unit = cstr(mr.get("custom_client_unit") or "")
	subject = _("New SIMS request {0} — ready for withdrawal").format(mr.name)
	body = _(
		"Client <b>{0}</b>{1} submitted requisition <b>{2}</b>.<br>"
		"Status: Ready for Withdrawal.<br>"
		"Open Issue Desk to retrieve and issue."
	).format(
		frappe.utils.escape_html(client),
		f" ({frappe.utils.escape_html(unit)})" if unit else "",
		frappe.utils.escape_html(mr.name),
	)
	notify_role(
		"Supply Group Operator",
		subject=subject,
		body=body,
		doctype="Material Request",
		docname=mr.name,
	)


def notify_requisition_released(mr, stock_entry: str | None = None):
	"""After issue → status Released → notify Client (owner) and Commanders."""
	client = cstr(mr.get("custom_client") or "")
	subject = _("SIMS request {0} released").format(mr.name)
	se_note = (
		_("<br>Stock Entry: <b>{0}</b>").format(frappe.utils.escape_html(stock_entry))
		if stock_entry
		else ""
	)
	body = _(
		"Requisition <b>{0}</b> for <b>{1}</b> has been <b>Released</b>.{2}"
	).format(
		frappe.utils.escape_html(mr.name),
		frappe.utils.escape_html(client or mr.owner),
		se_note,
	)

	recipients = set()
	# Client who owns the requisition
	if mr.owner:
		recipients.add(mr.owner)
	# Any user matching client full name with SIMS Client role (best-effort)
	if client:
		for name in frappe.get_all(
			"User",
			filters={"full_name": client, "enabled": 1},
			pluck="name",
		):
			recipients.add(name)

	notify_users(
		recipients,
		subject=subject,
		body=body + _("<br>You may print forms from the Material Request (SIMS Prints)."),
		doctype="Material Request",
		docname=mr.name,
	)

	notify_role(
		"Commander User",
		subject=subject,
		body=body + _("<br>Open Commander Dashboard / reports to monitor."),
		doctype="Material Request",
		docname=mr.name,
	)
