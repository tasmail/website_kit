"""The shipped objects as data: Builder Pages, Components and the client script, with a content hash for each.

`page_specs()` and friends are pure and deterministic: the same release always gives the same bytes. The sync step
(`website_kit/pages/sync.py`) compares these hashes with what it recorded to decide, object by object, what may be written
(policy 5.8 of the analysis, in `website_kit/pages/policy.py`).
"""

from pathlib import Path

from . import catalogue, sections
from .blocks import call, digest, dump
from .content import LANGUAGES, ROUTES, TEXT

PAGE_KEYS = ("home", "about", "contact", "privacy")
# Not in PAGE_KEYS and not in `all_specs()`: the page exists only on a site that has foss_booking, so it is outside the content lock.
BOOKING_KEY = "booking"
SCRIPT_NAME = "WK Contact"
SCRIPT_FILE = Path(__file__).with_name("wk_contact.js")
# Which page of which kind lives in a Builder Page of this name.
PAGE_NAME = "wk-{key}-{lang}"
NOTFOUND_NAME = "wk-notfound"
NOTFOUND_ROUTE = "404"  # Builder renders the published page with this route as the site's not-found page
COMPONENT_KINDS = tuple(sections.COMPONENTS)
ROUTES_HOME = ROUTES["home"]["uk"]


def component_definitions() -> dict:
	"""`{component_id: root block}` for the shared header, footer and call to action in both languages."""
	return {
		sections.component_id(kind, lang): build(lang)
		for kind, build in sections.COMPONENTS.items()
		for lang in LANGUAGES
	}


def component_specs() -> list[dict]:
	specs = []
	for component_id, definition in component_definitions().items():
		fields = {"component_id": component_id, "component_name": definition["blockName"], "block": dump(definition)}
		specs.append({"kind": "Builder Component", "name": component_id, "fields": fields, "hash": digest(fields)})
	return specs


def script_text() -> str:
	return SCRIPT_FILE.read_text(encoding="utf-8")


def script_spec() -> dict:
	fields = {"script_type": "JavaScript", "script": script_text()}
	return {"kind": "Builder Client Script", "name": SCRIPT_NAME, "fields": fields, "hash": digest(fields)}


def _page_spec(key, lang, definitions) -> dict:
	t = TEXT[lang]
	tree = sections.page_tree(lang, key, definitions)
	fields = {
		"page_title": t[f"{key}_title"],
		"route": ROUTES[key][lang],
		"language": lang,
		"meta_description": t[f"{key}_description"],
		"blocks": dump(tree),
		"head_html": call("wk_head", lang, key),
		"published": 1,
		# The privacy text holds placeholders until the customer fills them in, and the booking page repeats the booking
		# site's own page: neither is indexed as shipped.
		"disable_indexing": 1 if key in ("privacy", BOOKING_KEY) else 0,
		"page_data_script": {
			"home": catalogue.DATA_SCRIPT,
			"contact": catalogue.CONTACT_SCRIPT,
			"privacy": catalogue.CONTACT_SCRIPT,
			BOOKING_KEY: catalogue.BOOKING_SCRIPT,
		}.get(key, ""),
		"client_scripts": [SCRIPT_NAME] if key == "contact" else [],
	}
	return {
		"kind": "Builder Page",
		"name": PAGE_NAME.format(key=key, lang=lang),
		"fields": fields,
		"hash": digest(fields),
		"key": key,
		"lang": lang,
	}


def page_specs() -> list[dict]:
	definitions = component_definitions()
	return [_page_spec(key, lang, definitions) for key in PAGE_KEYS for lang in LANGUAGES]


def booking_specs() -> list[dict]:
	"""The online booking page in both languages, for a site that has foss_booking (the sync step decides; this is pure)."""
	definitions = component_definitions()
	return [_page_spec(BOOKING_KEY, lang, definitions) for lang in LANGUAGES]


def notfound_spec() -> dict:
	"""One page for both languages: its texts and links come from `wk_text` and `wk_url`, in the language of the request."""
	fields = {
		"page_title": TEXT["en"]["notfound_title"],
		"route": NOTFOUND_ROUTE,
		"language": "",
		"meta_description": "",
		"blocks": dump(sections.notfound_tree()),
		"head_html": call("wk_head", "uk", "notfound"),
		"published": 1,
		"disable_indexing": 1,
		"page_data_script": "",
		"client_scripts": [],
	}
	return {
		"kind": "Builder Page",
		"name": NOTFOUND_NAME,
		"fields": fields,
		"hash": digest(fields),
		"key": "notfound",
		"lang": "",
	}


def all_specs() -> list[dict]:
	"""Dependencies first: the script and the components, then the pages that use them."""
	return [script_spec(), *component_specs(), *page_specs(), notfound_spec()]
