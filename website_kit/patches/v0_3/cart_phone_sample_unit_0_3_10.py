"""Release 0.3.10: the cart fits a phone screen (a rule of the shop sheet) and the product page of a sample shows its unit in the visitor's
language. Frappe keeps a rendered page in its cache by path and language, so the product pages rendered by 0.3.9 would keep the
untranslated unit until they expire; the cache is cleared once. Existing sample products and their units are not touched. The patch
also is the reason a migrate runs for this release (see `docs/releasing.md`). Idempotent."""

from frappe.website.utils import clear_website_cache


def execute():
	clear_website_cache()
