"""Release 0.3.12: the list view of the catalogue fits a phone screen for a signed-in customer (a rule of the shop sheet). Frappe keeps a
rendered page in its cache by path and language, and the page links the stylesheet with the version, so the cache is cleared once to
make the pages rendered by 0.3.11 link the new one. The patch also is the reason a migrate runs for this release (see
`docs/releasing.md`). Idempotent."""

from frappe.website.utils import clear_website_cache


def execute():
	clear_website_cache()
