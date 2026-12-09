"""Release 0.3.13: the rental box of a product page fits a phone screen (a rule of the shop sheet) and the title of the login page is
translated. Frappe keeps a rendered page in its cache by path and language, and the page links the stylesheet with the version, so the
cache is cleared once to make the pages rendered by 0.3.12 link the new stylesheet and show the translated title. The patch also is the
reason a migrate runs for this release (see `docs/releasing.md`). Idempotent."""

from frappe.website.utils import clear_website_cache


def execute():
	clear_website_cache()
