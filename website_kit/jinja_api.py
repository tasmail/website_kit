"""Jinja functions for the Builder pages (registered in hooks.py as methods; every function of this module is a global).

Builder renders block text, `head_html` and attributes through Jinja, so a page asks for site data with a call such as
`{{ wk_brand('uk') }}` and never has the data written into its source. Every function escapes what it returns, never raises
(a failing call would turn the page into a 500; the error is logged and an empty string returned) and does at most a few
cached reads, so a cached page costs nothing at request time.
"""

import frappe
import frappe.utils

from . import __version__, contact, partners, runtime
from .pages import footer, header, markup
from .pages.content import ROUTES, TEXT, URLS
from .safe import never_raises
from .theme.escape import esc, safe_url


def _text(lang):
	return TEXT.get(lang) or TEXT["uk"]


def _brand_text() -> str:
	settings = contact.kit_settings()
	return (
		(settings.brand_name if settings else "") or frappe.get_website_settings("app_name") or frappe.local.site or ""
	)


@never_raises
def wk_brand(lang="uk"):
	return esc(_brand_text())


@never_raises
def wk_controller(lang="uk"):
	settings = contact.kit_settings()
	name = (settings.controller_name if settings else "") or ""
	return esc(name or _text(lang)["privacy_placeholder_controller"])


@never_raises
def wk_contact_list(lang="uk", variant="card"):
	return markup.contact_list(_text(lang), contact.contact_info(), variant)


@never_raises
def wk_contact_form(lang="uk"):
	"""The form while it may be shown, else the mail-to and phone block. A form that posts without the guard never exists."""
	text = _text(lang)
	if contact.form_state().render:
		privacy = URLS["privacy"].get(lang, URLS["privacy"]["uk"]) if contact.privacy_ready() else ""
		return markup.contact_form(text, privacy)
	return markup.fallback(text, contact.contact_info())


@never_raises
def wk_contact_aside(lang="uk"):
	"""The contact facts card next to the form; empty while the fallback block (which lists the facts) is shown."""
	if not contact.form_state().render:
		return ""
	return markup.contact_aside(_text(lang), contact.contact_info())


@never_raises
def wk_privacy_captcha(lang="uk"):
	"""The reCAPTCHA paragraph of the privacy page, only while the form that uses it is shown."""
	if not contact.form_state().render:
		return ""
	text = _text(lang)
	return (
		f'<div class="wk-contact__stack wk-contact__stack--tight"><h2 class="wk-contact__flush">{esc(text["privacy3_title"])}</h2>'
		f'<p class="wk-contact__flush">{esc(text["privacy3_text"])}</p></div>'
	)


@never_raises
def wk_booking_embed(lang="uk"):
	"""The online booking frame of the booking page: the script of the booking app (it adds the frame and sizes it), with a plain link
	for a browser without scripts; a short note while the booking app offers no page (it is off, or not installed)."""
	lang = _language(lang)
	text = _text(lang)
	for partner in partners.contributions(lang):
		embed = partner.get("embed")
		if partners.valid_path(embed):
			link = f"{esc(partner['path'])}?lang={lang}"
			return (
				f'<script src="{esc(embed)}" data-lang="{lang}"></script>'
				f'<noscript><a href="{link}">{esc(text["booking_open"])}</a></noscript>'
			)
	return f'<p style="margin:0">{esc(text["booking_closed"])}</p>'


@never_raises
def wk_head(lang="uk", key="home"):
	"""The `<head>` additions of a standard page: the kit stylesheets, robots, hreflang pairs, Organization data, guard client."""
	settings = contact.kit_settings()
	allow = bool(settings and settings.allow_search_engines)
	theme = safe_url(settings.theme_file_url) if settings else ""
	theme_css = f"{theme}?v={settings.theme_hash}" if theme else ""
	alternates = []
	if key in ROUTES and all(
		frappe.db.exists("Builder Page", {"route": route, "published": 1}) for route in ROUTES[key].values()
	):
		alternates = [(code, frappe.utils.get_url(URLS[key][code])) for code in URLS[key]]
		alternates.append(("x-default", frappe.utils.get_url(URLS[key]["uk"])))
	info = contact.contact_info()
	organization = (
		markup.organization_data(_brand_text(), frappe.utils.get_url(), info.get("email"), info.get("phone"))
		if key == "home" and allow
		else None
	)
	guard_key = contact.form_state().site_key if key == "contact" else ""
	return markup.head_tags(
		base_css=f"{runtime.BASE_CSS}?v={__version__}",
		theme_css=theme_css,
		robots_closed=False,  # the robots meta tag comes from the page context (runtime.update_website_context): once, not twice
		alternates=alternates,
		organization=organization,
		guard_site_key=guard_key,
		language=lang if key in ROUTES and lang in TEXT else "",
	)


def _language(lang) -> str:
	"""The language of the header: the one the page asks for, else the request language when the kit has texts for it, else English."""
	if lang in TEXT:
		return lang
	current = (getattr(frappe.local, "lang", "") or "en")[:2]
	return current if current in TEXT else "en"


def _published_pages(lang) -> tuple[set, bool, set]:
	"""The kit pages of `lang` that exist as published Builder pages, whether the home page of the other language does, and the
	routes of every published kit page of both languages."""
	if not frappe.db.exists("DocType", "Builder Page"):
		return set(), False, set()
	other = TEXT[lang]["lang_switch_code"]
	routes = frappe.get_all(
		"Builder Page",
		filters={"published": 1, "route": ["in", [r for k in ROUTES.values() for r in k.values()]]},
		pluck="route",
	)
	published = {key for key in header.KIT_KEYS if ROUTES[key][lang] in routes}
	return published, ROUTES["home"][other] in routes, set(routes)


def _site_items(lang) -> list:
	"""The top bar items of Website Settings (one level of children), labels translated into `lang` (the language of the
	header, not the request's: a Builder page is in the language of its route); the shop entry only while the shop has products."""
	from . import shop

	rows = frappe.get_website_settings("top_bar_items") or []
	children = {}
	for row in rows:
		if row.parent_label:
			children.setdefault(row.parent_label, []).append(row)
	items = [
		{
			"label": frappe._(row.label, lang=lang),
			"url": row.url or "",
			"new_tab": bool(row.open_in_new_tab),
			"children": [
				{
					"label": frappe._(child.label, lang=lang),
					"url": child.url or "",
					"new_tab": bool(child.open_in_new_tab),
				}
				for child in children.get(row.label, [])
			],
		}
		for row in rows
		if not row.parent_label
	]
	return _with_partners(shop.visible_menu(items), lang)


def _with_partners(items, lang) -> list:
	"""`items` plus one entry per partner contribution (`partners.contributions`), unless the site already links that path."""
	taken = {header._path(url) for item in items for url in [item["url"], *(c["url"] for c in item["children"])]}
	taken.discard("")
	added = []
	for partner in partners.contributions(lang):
		path = header._path(partner["path"])
		if not path or path in taken:
			continue
		taken.add(path)
		added.append(
			{
				"label": frappe._(partner["label"], lang=lang),
				"url": f"{partner['path']}?lang={lang}",
				"new_tab": False,
				"children": [],
			}
		)
	return items + added if added else items


def _request_path() -> str:
	"""The path of the page being rendered (no query), empty outside a request.

	`frappe.local.path` is what Frappe resolved the request to (`/about.html` and `/index` are already the page they stand for),
	so it comes first; the raw request path is the fallback when Frappe has not set it."""
	resolved = getattr(frappe.local, "path", "") or ""
	if resolved:
		return resolved
	request = getattr(frappe.local, "request", None)
	return (getattr(request, "path", "") or "") if request else ""


@never_raises
def wk_header(lang="", hide_login=""):
	"""The content of the site header, for the Builder pages (`lang` given) and the stock navbar (`lang` empty: request language).

	One function for both, so the menu is the same on every page: the kit pages that exist, the site's own top bar items, the
	other language and one static account link. The result never depends on the visitor, because Frappe caches a page by path
	and language only.
	"""
	lang = _language(lang)
	published, other_available, routes = _published_pages(lang)
	return header.inner(
		lang=lang,
		published=published,
		other_available=other_available,
		site_items=_site_items(lang),
		hide_login=bool(hide_login),
		brand_html=esc(_brand_text()),
		logo_url=frappe.get_website_settings("banner_image") or "",
		switch_url=header.switch_target(_request_path(), lang, routes),
	)


@never_raises
def wk_footer(lang=""):
	"""The content of the footer for pages that are not made of blocks (the not-found page); the language is the request's when empty."""
	lang = _language(lang)
	info = contact.contact_info()
	facts = markup.contact_list(TEXT[lang], info, "footer")
	return footer.inner(lang=lang, brand_html=esc(_brand_text()), facts_html=facts)


@never_raises
def wk_text(key="", lang=""):
	"""One text of the standard pages in the language of the request (one page, both languages); an unknown key gives nothing."""
	return esc(TEXT[_language(lang)].get(key, ""))


@never_raises
def wk_url(key="home", lang=""):
	"""The URL of a standard page in the language of the request."""
	return esc(URLS.get(key, {}).get(_language(lang), ""))
