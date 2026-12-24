"""`/account`: the target of the header's account link. It shows nothing; it sends the visitor on by user type (`website_kit.account`).

The answer depends on who asks, so it is never cached: a temporary redirect, and Frappe sends `Cache-Control: no-store` with it."""

import frappe

from website_kit import account

no_cache = 1


def desk_path(user):
	"""Frappe's own default path for a user of the Desk (the default app, `/app/home` with ERPNext); `None` when it has none."""
	if user == "Guest":
		return None
	try:
		from frappe.apps import get_default_path  # not in every release of Frappe 15

		return get_default_path()
	except Exception:
		return None


def get_context(context):
	user = frappe.session.user
	user_type = None if user == "Guest" else frappe.get_cached_value("User", user, "user_type")
	where = None if user_type == "Website User" else desk_path(user)
	frappe.local.flags.redirect_location = account.target(user, user_type, where, frappe.form_dict.get("_lang"))
	raise frappe.Redirect(302)
