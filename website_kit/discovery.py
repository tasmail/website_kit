"""What the kit tells crawlers about the pages that partner apps offer (the entry in the sitemap, and llms.txt).

A partner page is listed only when all of these hold: a partner contributes it (`partners.contributions`), the partner marks it
`indexable`, the owner has opened the site to search engines (the kit setting), and the robots rules of the site do not forbid
it. Otherwise nothing is added and the stock sitemap is served as it is.
"""

from urllib import robotparser
from urllib.parse import quote

import frappe
import frappe.utils

from . import contact, partners

SITEMAP = "sitemap.xml"


def _robots():
	text = frappe.db.get_single_value("Website Settings", "robots_txt")
	if not text:
		return None
	parser = robotparser.RobotFileParser()
	parser.parse(text.splitlines())
	return parser


def pages() -> list[dict]:
	"""The partner pages crawlers may be told about, as `{label, path}` (the label in English); empty on any problem."""
	try:
		settings = contact.kit_settings()
		if not (settings and settings.allow_search_engines):
			return []
		found = [page for page in partners.contributions("en") if page.get("indexable") is True]
		robots = _robots() if found else None
		return [page for page in found if robots is None or robots.can_fetch("*", page["path"])]
	except Exception:
		partners.log_once("Website Kit: the partner pages for crawlers failed")
		return []


def _url(path) -> str:
	return frappe.utils.get_url(quote(path.lstrip("/").encode("utf-8")))


def sitemap_context(context) -> dict:
	"""Values for the context of the sitemap page: its `links` plus the partner pages. Empty for any other page and whenever there is
	nothing to add, so the sitemap of the site (Frappe's or Builder's, whichever is served) is untouched.

	It works on the links the served sitemap has already built, so it follows whichever of them the site uses."""
	if str(context.get("route") or "").strip("/") != SITEMAP:
		return {}
	links = list(context.get("links") or [])
	have = {link.get("loc") for link in links}
	added = [
		{"loc": _url(page["path"]), "lastmod": frappe.utils.nowdate()}
		for page in pages()
		if _url(page["path"]) not in have
	]
	return {"links": [*links, *added]} if added else {}


def llms_text(title, found) -> str:
	"""The text of llms.txt: the site title, a summary made of the page labels and a link to each partner page."""
	summary = ", ".join(page["label"] for page in found)
	lines = [f"# {title}", "", f"> {title}: {summary}.", "", "## Pages", ""]
	lines += [f"- [{page['label']}]({_url(page['path'])})" for page in found]
	return "\n".join(lines) + "\n"
