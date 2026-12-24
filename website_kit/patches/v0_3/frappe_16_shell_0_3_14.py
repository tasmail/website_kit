"""Release 0.3.14: on Frappe 16 the login, password and 404 pages get the site's header and footer back, and two shop icons and the
"Add to Cart" label show in full (rules of the shop sheet). Frappe keeps a rendered page in its cache by path and language, so the cache
is cleared once to make the pages rendered by 0.3.13 show the header and link the new stylesheet. The patch also is the reason a
migrate runs for this release (see `docs/releasing.md`). Idempotent."""

from frappe.website.utils import clear_website_cache


def execute():
	clear_website_cache()
