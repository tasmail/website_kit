"""Hook `before_request`: a signed-in customer keeps the language they chose with the kit's language button.

Frappe reads `?_lang=` first and then, for a signed-in user, the language of the User; the `preferred_language` cookie that the
button leaves is used for guests only. So a link without `_lang` (for example the redirect to the quotation after a rental
request) switched a customer back to the language of their profile. For a Website User asking for a website page with a
GET or HEAD request, the cookie now wins over the profile, but only with a language the kit has pages in, and never over `_lang`.
Users of the Desk, guests, forms, API calls and the Desk's own routes are not touched.
"""

import frappe

from .pages.content import LANGUAGES
from .runtime import is_public_path

COOKIE = "preferred_language"


def before_request() -> None:
	"""Runs after Frappe has set the request language (`HTTPRequest.set_lang`) and before the page is rendered."""
	request = getattr(frappe.local, "request", None)
	if (
		request is None
		or request.method not in ("GET", "HEAD")
		or frappe.session.user == "Guest"
		or "_lang" in frappe.form_dict
	):
		return
	code = request.cookies.get(COOKIE)
	if code in LANGUAGES and is_public_path(request.path):
		if frappe.get_cached_value("User", frappe.session.user, "user_type") == "Website User":
			frappe.local.lang = code
