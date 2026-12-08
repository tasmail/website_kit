"""`/account`: the target of the header's account link. It shows nothing; it sends the visitor on by user type (`website_kit.account`).

The answer depends on who asks, so it is never cached: a temporary redirect, and Frappe sends `Cache-Control: no-store` with it."""

import frappe

from website_kit import account

no_cache = 1


def get_context(context):
	user = frappe.session.user
	user_type = None if user == "Guest" else frappe.get_cached_value("User", user, "user_type")
	frappe.local.flags.redirect_location = account.target(user, user_type)
	raise frappe.Redirect(302)
