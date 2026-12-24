"""Release 0.3.15: on Frappe 16 a page without a breadcrumb (the cart, the booking page) gets the top margin of Frappe 15 back (a rule
of the base stylesheet). Frappe keeps a rendered page in its cache by path and language, so the cache is cleared once to make the pages
rendered by 0.3.14 link the new stylesheet. The patch also is the reason a migrate runs for this release (see `docs/releasing.md`).
Idempotent."""

from frappe.website.utils import clear_website_cache


def execute():
	clear_website_cache()
