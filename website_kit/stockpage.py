"""What the stock navbar adds besides the menu, as pure functions (no Frappe).

Frappe's own pages (login, update-password, signup) replace the whole `head_include` block, so the kit's stylesheet links would never
reach them; the WK Navbar template therefore emits the links itself, and the two scripts below with them:

* the file-uploader guard: Frappe's website bundle calls `frappe.require("file_uploader.bundle.js")` on every page, and on a website
  page `frappe.boot.assets_json` does not exist, so the call fails with an uncaught promise rejection. The guard wraps
  `frappe.require` the moment the bundle assigns it and skips only that one call while the asset map is missing;
* the Webshop strings: Frappe loads no translations into website pages, so the JavaScript of Webshop (`__("Add to Cart")`) stays
  English. The server translates the strings that Webshop's scripts use and hands them over inside one inline script.
"""

import functools
from pathlib import Path

from .pages.markup import json_script
from .theme.escape import esc

# Rows of uk.csv with this context are the shop wording where Frappe's translation of the same word means something else on a shop
# page ("Submit" is "Провести", a posting, in the Desk). Only `translated()` asks for the context, so the Desk is not affected.
CONTEXT = "Webshop page"
# The context of the unit rows of uk.csv: Webshop prints the name of a unit as it is, so the stock unit "Nos" of the sample products
# is translated by the kit for the shop page only; a row without a context would also replace ERPNext's "Пп" in the Desk.
UNIT_CONTEXT = "Shop unit"
JS_SOURCES = Path(__file__).resolve().parent / "translations" / "webshop_js_sources.txt"

# Installed in the navbar, i.e. after `window.frappe = {}` of the page head and before the website bundle.
GUARD_SCRIPT = """(function (f) {
	var wrapped;
	var guard = function (original) {
		return function (links) {
			if (links === "file_uploader.bundle.js" && !(f.boot && f.boot.assets_json)) return Promise.resolve();
			return original.apply(this, arguments);
		};
	};
	if (typeof f.require === "function") wrapped = guard(f.require);
	Object.defineProperty(f, "require", {
		configurable: true,
		enumerable: true,
		get: function () { return wrapped; },
		set: function (fn) { wrapped = typeof fn === "function" ? guard(fn) : fn; }
	});
})(window.frappe);"""


# The language button of a page that is not a kit page leads to the same address with `?_lang=<code>`; Frappe reads it for this
# request only, so the page also keeps it for the next ones in the cookie that Frappe reads for a guest.
LANG_SCRIPT = """(function () {
	var m = /[?&]_lang=(uk|en)(?:&|$)/.exec(location.search);
	if (m) document.cookie = "preferred_language=" + m[1] + ";path=/;max-age=31536000;SameSite=Lax" + (location.protocol === "https:" ? ";Secure" : "");
})();"""


# Frappe's own pages that override `{% block head_include %}` (checked in frappe/www and webshop/www of version 15): everything the
# kit puts into `head_include` is lost there, so the navbar links the sheets. On every other page `head_include` carries them and the
# navbar must not repeat them.
HEAD_REPLACED = ("login", "update-password", "error", "shop-by-category")


def replaces_head(route) -> bool:
	"""True for a page whose template replaces the head block, so the stylesheet links have to come from the navbar."""
	return str(route or "").strip("/") in HEAD_REPLACED


# Frappe's own pages that Frappe 16 renders without the site's navbar or footer (Frappe 15 renders both): the login page shows the
# navbar only with the language picker of Website Settings, the password page and the stock 404 page show neither. The kit's
# stylesheets reach the login and password pages through the navbar, so those pages lost the kit's look too. Frappe 16 renders the
# template the website context names, so `shell_values` points such a page at `SHELL_TEMPLATE`, which extends it and gives both blocks
# back. The 403 page (`www/message.html`) is left out: Frappe 15 also hides the header and footer of that full-page message.
SHELL_PAGES = ("www/login.html", "www/update-password.html", "www/404.html")
SHELL_TEMPLATE = "website_kit/templates/wk_shell.html"


def shell_values(template, frappe_version: str, body_class: str = "") -> dict:
	"""The website context values that render a page of `SHELL_PAGES` with the navbar and footer on Frappe 16 or later; empty for any
	other page or an older Frappe (Frappe 15 renders the page's own source and would ignore the template anyway).

	The body also gets the class `wk-shell`: Frappe 16's 404 page paints the body grey in an inline style, which the kit sheet
	outranks only with that class."""
	major = str(frappe_version).split(".")[0]
	if template not in SHELL_PAGES or not major.isdigit() or int(major) < 16:
		return {}
	return {"template": SHELL_TEMPLATE, "wk_shell_page": template, "body_class": f"{body_class or ''} wk-shell".strip()}


def links(base_css: str, theme_css: str = "", shop_css: str = "") -> str:
	"""The stylesheet links: the base sheet, the generated token file, and the shop sheet on shop pages.

	The caller passes URLs it has already validated (`runtime.theme_link`); they are escaped here as attribute values."""
	hrefs = [base_css, theme_css, shop_css]
	return "".join(f'<link rel="stylesheet" href="{esc(href)}">' for href in hrefs if href)


def i18n(messages: dict) -> str:
	"""The translated Webshop strings as one inline script that merges them into `frappe._messages`; empty for no strings.

	The strings are a JSON object literal written by `json_script` (`<`, `>`, `&` and braces inside a value are escaped). Frappe
	rewrites the opening tag of every script of a web template and drops its attributes, so a `type="application/json"` block would
	run as JavaScript: the data travels inside the one script instead."""
	if not messages:
		return ""
	return f"<script>(function (f) {{ f._messages = Object.assign(f._messages || {{}}, {json_script(messages)}); }})(window.frappe);</script>"


def scripts(*, guard: bool, messages: dict) -> str:
	"""Both scripts, in the order they must run."""
	return (f"<script>{GUARD_SCRIPT}\n{LANG_SCRIPT}</script>" if guard else "") + i18n(messages)


@functools.cache
def js_sources() -> tuple[str, ...]:
	"""The source strings that Webshop's browser scripts translate (translations/webshop_js_sources.txt)."""
	lines = JS_SOURCES.read_text(encoding="utf-8").splitlines()
	return tuple(line for line in lines if line and not line.startswith("#"))


def translated(translate) -> dict:
	"""`{source: translation}` for the Webshop script strings; `translate(source, context)` is `frappe._` with the context as the
	second argument. A row with the context `CONTEXT` wins, else the ordinary translation; strings without one are left out."""
	found = {source: translate(source, CONTEXT) for source in js_sources()}
	return {source: text for source, text in found.items() if text and text != source}
