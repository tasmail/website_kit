"""Where the account link of the header leads. Pure function (no Frappe import); `www/account.py` calls it.

The link is one static address for every visitor, because Frappe caches pages by path and language only. Frappe's own login would
send a System User on to `/me` (the customer portal) when asked for it, and a Website User to the home page of the site (the kit's
Home page while the "Public website" switch is on). So the decision is made here, per request.
"""

LOGIN = "/login?redirect-to=/account"  # after the login the visitor comes back here and the rule below sends them on
DESK = "/app"
PORTAL = "/me"


def target(user: str, user_type: str | None) -> str:
	"""A guest goes to the login form, a System User to the Desk, any other user to the portal."""
	if user == "Guest":
		return LOGIN
	return DESK if user_type == "System User" else PORTAL
