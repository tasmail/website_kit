"""llms.txt: a short plain-text index of the site for language-model crawlers.

Served only where a partner app contributes an indexable page and the site is open to search engines; anywhere else the address is a
plain 404, as on a site without the kit."""

import frappe

from website_kit import discovery
from website_kit.jinja_api import _brand_text

base_template_path = "www/llms.txt"
no_cache = 1


def get_context(context):
	found = discovery.pages()
	if not found:
		raise frappe.PageDoesNotExistError
	return {"llms_text": discovery.llms_text(_brand_text(), found)}
