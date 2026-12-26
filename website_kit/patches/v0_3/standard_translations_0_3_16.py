"""Release 0.3.16: the kit's uk.csv no longer gives its own value for a text that Frappe or ERPNext already translate ("Item Code"
and "Qty" of the shop pages now read as ERPNext has them), and rows that repeated the standard value are gone. Frappe keeps a rendered
page in its cache by path and language, so the cache is cleared once to show the standard words. The patch also is the reason a
migrate runs for this release (see `docs/releasing.md`). Idempotent."""

from frappe.website.utils import clear_website_cache


def execute():
	clear_website_cache()
