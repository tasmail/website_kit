"""The footer content of the pages that are not made of blocks: the not-found page and, through the stock footer template, every
Frappe page (shop, product, cart, quotations, login, booking). The Builder pages carry the same four links, contact facts and
copyright line as blocks, so the footer is the same on every page.

Pure. `brand_html` and `facts_html` are already escaped by their callers (`jinja_api`); `site_items` are the Website Settings
footer items as `{label, url, new_tab, children}`, appended after the four links.
"""

from ..theme.escape import esc
from .content import TEXT, URLS
from .header import link_url

LINKS = (("home", "menu_home"), ("about", "menu_about"), ("contact", "menu_contact"), ("privacy", "footer_privacy"))


def _anchor(item) -> str:
	url = link_url(item.get("url"))
	tab = ' target="_blank" rel="noopener"' if item.get("new_tab") else ""
	return f'<a href="{esc(url)}"{tab}>{esc(item.get("label"))}</a>' if url else ""


def _site_item(item) -> str:
	children = "".join(f"<li>{anchor}</li>" for anchor in map(_anchor, item.get("children") or []) if anchor)
	if children:
		return f'<li>{esc(item.get("label"))}<ul class="wk-footer__sub">{children}</ul></li>'
	anchor = _anchor(item)
	return f"<li>{anchor}</li>" if anchor else ""


def inner(*, lang, brand_html, facts_html, site_items=()) -> str:
	"""The markup inside `<footer class="wk-footer">`."""
	lang = lang if lang in TEXT else "en"
	text = TEXT[lang]
	items = "".join(f'<li><a href="{esc(URLS[key][lang])}">{esc(text[label])}</a></li>' for key, label in LINKS)
	items += "".join(map(_site_item, site_items))
	return (
		'<div class="wk-container wk-footer__inner">'
		f'<nav aria-label="{esc(text["footer_nav"])}"><ul class="wk-footer__links">{items}</ul></nav>'
		f'{facts_html}<p class="wk-footer__copy">&copy; {brand_html}</p></div>'
	)
