"""Release 0.3.7: the stock footer template (shop, product, cart, quotations, login, booking pages) renders the shared footer of the
Builder pages, and the form fields of the shop get a border and a focus ring. Frappe keeps a rendered page in its cache by path and
language, so the pages rendered by 0.3.6 would keep the old footer until they expire; the cache is cleared once. The Web Template is
a standard one, read from the app's file on every render, so nothing is stored to refresh. The patch also is the reason a migrate
runs for this release (see `docs/releasing.md`). Idempotent."""

from frappe.website.utils import clear_website_cache

from website_kit import install


def execute():
	install.after_migrate()
	clear_website_cache()
