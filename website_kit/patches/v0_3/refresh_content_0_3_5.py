"""Release 0.3.5 adds the online booking page for a site that has foss_booking. Press runs `bench migrate` for a site update only when
`patches.txt` (or `hooks.py`, fixtures, DocType files) changed, so this patch makes sure that a migrate runs and that the pages catch
up (the page is written only when foss_booking is installed; a page the owner edited is never overwritten). Idempotent."""

from frappe.website.utils import clear_website_cache

from website_kit import install


def execute():
	install.after_migrate()
	clear_website_cache()
