"""Where the account link of the header leads. Pure function (no Frappe import); `www/account.py` calls it.

The link is one static address for every visitor, because Frappe caches pages by path and language only. Asked for with
`?redirect-to=/me`, Frappe's login would send a user of the Desk to the customer portal; asked for without it, it would send a Website
User to the home page of the site (the kit's Home page while the "Public website" switch is on). So the decision is made here, per
request, with the same split as `frappe/www/login.py`: a Website User is a customer, every other user type works in the Desk.
"""

LOGIN = "/login?redirect-to=/account"  # after the login the visitor comes back here and the rule below sends them on
DESK = "/app"
PORTAL = "/me"


def target(user: str, user_type: str | None, desk_path: str | None = None) -> str:
	"""A guest goes to the login form, a Website User to the portal, every other user to the Desk (`desk_path`: Frappe's default
	path for the user, where the site has one)."""
	if user == "Guest":
		return LOGIN
	if user_type == "Website User":
		return PORTAL
	return desk_path or DESK
