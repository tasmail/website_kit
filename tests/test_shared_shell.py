"""The header and the footer are the same markup on every page: a Builder page (blocks that call the kit functions), the stock
Navbar and Footer web templates (shop, product, cart, quotations, login, booking pages) and the not-found page.

`golden/shared_shell_0_3_9.json` holds the HTML of both, rendered by the code of 0.3.7 with `rendered()` below, and edited by hand once for 0.3.9: the account link `/login?redirect-to=/me` became `/account`, nothing else. The test renders the
Builder block tree and the stock template for the same site data and compares them with each other and with the golden file; a
change of the shared markup is a new golden file, made on purpose."""

import html
import importlib
import json
import re
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment

from website_kit.pages import sections
from website_kit.pages.content import LANGUAGES

TEMPLATES = Path(__file__).resolve().parent.parent / "website_kit" / "website_kit" / "web_template"
GOLDEN = Path(__file__).with_name("golden") / "shared_shell_0_3_9.json"
INFO = {"email": "hello@shop.example", "phone": "+38 (044) 123-45-67", "address": "Kyiv\nKhreshchatyk 1"}
TOP = [
	SimpleNamespace(label="Blog", url="/blog", open_in_new_tab=0, parent_label=""),
	SimpleNamespace(label="Docs", url="/docs", open_in_new_tab=1, parent_label=""),
]
FOOTER = [
	SimpleNamespace(label="Terms", url="/terms", open_in_new_tab=0, parent_label=""),
	SimpleNamespace(label="Partners", url="", open_in_new_tab=0, parent_label=""),
	SimpleNamespace(label="Docs", url="https://docs.example/x", open_in_new_tab=1, parent_label="Partners"),
	SimpleNamespace(label="Bad", url="javascript:alert(1)", open_in_new_tab=0, parent_label="Partners"),
]
VOID = {"img", "br", "hr", "input"}
# The fieldnames of the Website Settings doctype that the kit reads. `frappe.get_website_settings(key)` is `doc.get(key)` of that
# document: a key that is not a field (such as `footer_address`, which exists only in the page context) gives None.
WEBSITE_SETTINGS_FIELDS = {
	"address",
	"app_name",
	"banner_image",
	"copyright",
	"footer_items",
	"top_bar_items",
}


def site(kit, lang, footer_items=(), **settings):
	"""The fixed site data of the golden file, with the request in `lang`; `settings` are more Website Settings values."""
	frappe = kit.api.frappe
	frappe.local.lang = lang
	frappe.local.site = "shop.example"
	frappe.db.exists = lambda *args: False  # no Builder page: the menu is the site's own items
	rows = {"top_bar_items": TOP, "footer_items": list(footer_items), **settings}
	assert set(rows) <= WEBSITE_SETTINGS_FIELDS, "not a Website Settings field"
	frappe.get_website_settings = lambda key: rows.get(key) if key in WEBSITE_SETTINGS_FIELDS else None
	kit.api.contact.kit_settings = lambda: SimpleNamespace(brand_name="Shop & Co")
	kit.api.contact.contact_info = lambda: INFO
	kit.api.contact.form_state = lambda: SimpleNamespace(render=True)


def environment(kit):
	env = Environment()
	functions = ("wk_header", "wk_footer", "wk_contact_list", "wk_brand")
	env.globals.update({name: getattr(kit.api, name) for name in functions}, _=lambda text: text)
	return env


def builder_html(env, tree) -> str:
	"""A Builder block tree as the page shows it: the element, its classes and attributes, the text through Jinja, the children."""
	attrs = {**tree.get("attributes", {}), **tree.get("customAttributes", {})}
	if tree.get("classes"):
		attrs["class"] = " ".join(tree["classes"])
	text = "".join(f' {key}="{html.escape(str(value))}"' for key, value in attrs.items())
	inner = env.from_string(tree.get("innerHTML") or "").render()
	inner += "".join(builder_html(env, child) for child in tree.get("children", []))
	element = tree["element"]
	if tree.get("originalElement") == "__raw_html__":
		return inner  # the markup of a raw block, without Builder's wrapper element
	return f"<{element}{text}>" + ("" if element in VOID else inner + f"</{element}>")


def stock_html(env, name) -> str:
	return env.from_string((TEMPLATES / name / f"{name}.html").read_text(encoding="utf-8")).render(
		wk={"links": "", "scripts": "", "brand_name": "x"}, hide_login=False
	)


def squeeze(text) -> str:
	return re.sub(r">\s+<", "><", text).strip()


def rendered(kit) -> dict:
	"""The header and the footer of a Builder page, of the stock templates and of the not-found page, in both languages."""
	out, env = {}, environment(kit)
	for lang in LANGUAGES:
		site(kit, lang)
		stock_navbar = stock_html(env, "wk_navbar")
		out[f"builder_footer_{lang}"] = builder_html(env, sections.footer_definition(lang))
		out[f"stock_footer_{lang}"] = stock_html(env, "wk_footer")
		out[f"notfound_footer_{lang}"] = builder_html(env, sections.notfound_tree()[0]["children"][-1])
		out[f"builder_header_{lang}"] = builder_html(env, sections.header_definition(lang))
		out[f"stock_header_{lang}"] = re.search(r"<header.*?</header>", stock_navbar, re.S).group(0)
	return {name: squeeze(value) for name, value in out.items()}


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_footer_is_the_same_on_the_builder_pages_the_stock_pages_and_the_not_found_page(kit, lang):
	now = rendered(kit)
	assert now[f"stock_footer_{lang}"] == now[f"builder_footer_{lang}"] == now[f"notfound_footer_{lang}"]
	assert "wk-footer__links" in now[f"stock_footer_{lang}"] and "Shop &amp; Co" in now[f"stock_footer_{lang}"]


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_header_is_the_same_on_the_builder_pages_and_the_stock_pages(kit, lang):
	now = rendered(kit)
	assert now[f"stock_header_{lang}"] == now[f"builder_header_{lang}"]
	assert "wk-menu" in now[f"stock_header_{lang}"]


def test_the_shared_markup_is_the_golden_one(kit):
	assert rendered(kit) == json.loads(GOLDEN.read_text(encoding="utf-8"))


def test_the_stock_footer_template_holds_no_markup_of_its_own():
	source = (TEMPLATES / "wk_footer" / "wk_footer.html").read_text(encoding="utf-8")
	assert (
		re.sub(r"\{#.*?#\}", "", source, flags=re.S).strip()
		== """<footer class="wk-footer">{{ wk_footer('') }}</footer>"""
	)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_footer_items_of_website_settings_follow_the_four_links(kit, lang):
	env = environment(kit)
	site(kit, lang, FOOTER)
	text = squeeze(stock_html(env, "wk_footer"))
	assert '<li><a href="/terms">Terms</a></li>' in text
	assert (
		'<li>Partners<ul class="wk-footer__sub"><li><a href="https://docs.example/x" target="_blank" rel="noopener">Docs</a></li></ul></li>'
		in text
	)
	assert "javascript" not in text and text.index("/privacy") < text.index("/terms")
	site(kit, lang)
	assert "/terms" not in squeeze(stock_html(env, "wk_footer"))


def test_the_footer_links_are_underlined_by_the_kit_not_by_the_page():
	"""Frappe's stock pages reset `a { text-decoration }`, a Builder page keeps the browser's underline: the kit sets it."""
	css = (TEMPLATES.parent.parent / "public" / "css" / "wk.css").read_text(encoding="utf-8")
	assert re.search(r"(?m)^\.wk-footer a \{[^}]*text-decoration: underline;", css)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_a_footer_item_with_children_and_its_own_url_is_a_link(kit, lang):
	"""The old template linked the parent; without an address of its own it stays a plain label."""
	parent = SimpleNamespace(label="Legal", url="/legal", open_in_new_tab=1, parent_label="")
	child = SimpleNamespace(label="Terms", url="/terms", open_in_new_tab=0, parent_label="Legal")
	site(kit, lang, [parent, child])
	text = squeeze(stock_html(environment(kit), "wk_footer"))
	assert (
		'<li><a href="/legal" target="_blank" rel="noopener">Legal</a><ul class="wk-footer__sub"><li><a href="/terms">Terms</a></li></ul></li>'
		in text
	)
	site(
		kit,
		lang,
		[SimpleNamespace(label="Legal", url="javascript:alert(1)", open_in_new_tab=0, parent_label=""), child],
	)
	text = squeeze(stock_html(environment(kit), "wk_footer"))
	assert (
		'<li>Legal<ul class="wk-footer__sub"><li><a href="/terms">Terms</a></li></ul></li>' in text
		and "javascript" not in text
	)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_copyright_and_the_address_of_website_settings_stay_in_the_footer(kit, lang):
	env = environment(kit)
	site(kit, lang, copyright="(c) 2026 Old Name", address="Lviv, Rynok sq. 1")
	text = squeeze(stock_html(env, "wk_footer"))
	assert (
		'<p class="wk-footer__copy">&copy; (c) 2026 Old Name</p><p class="wk-footer__address">Lviv, Rynok sq. 1</p></div>'
		in text
	)
	assert "Shop &amp; Co" not in text
	assert (
		squeeze(builder_html(env, sections.notfound_tree()[0]["children"][-1])) == text
	)  # the not-found page prints the same
	site(kit, lang)  # not set: the brand name and no address paragraph, as in the golden file
	text = squeeze(stock_html(env, "wk_footer"))
	assert '<p class="wk-footer__copy">&copy; Shop &amp; Co</p></div>' in text and "wk-footer__address" not in text


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_copyright_and_the_address_are_escaped(kit, lang):
	site(kit, lang, copyright="<b>{{ 7*7 }} & Co</b>", address='<img src=x onerror="y">{% if 1 %}')
	text = stock_html(environment(kit), "wk_footer")
	assert "<b>" not in text and "<img" not in text and "{{" not in text and "{%" not in text
	assert (
		"&lt;b&gt;&#123;&#123; 7*7 &#125;&#125; &amp; Co&lt;/b&gt;" in text
		and "&lt;img src=x onerror=&quot;y&quot;&gt;" in text
	)


def test_the_release_patch_only_clears_the_page_cache():
	"""The migrate that runs the patch has already run `after_migrate`; the patch must not run it a second time."""
	calls = []
	stubs = {
		"frappe": types.ModuleType("frappe"),
		"frappe.website": types.ModuleType("frappe.website"),
		"frappe.website.utils": types.ModuleType("frappe.website.utils"),
	}
	stubs["frappe.website.utils"].clear_website_cache = lambda *args: calls.append("clear_website_cache")
	install = types.ModuleType("website_kit.install")
	install.after_migrate = lambda: calls.append("after_migrate")
	saved = {
		name: sys.modules.get(name)
		for name in (*stubs, "website_kit.install", "website_kit.patches.v0_3.refresh_footer_0_3_7")
	}
	try:
		sys.modules.update(stubs)
		sys.modules["website_kit.install"] = install
		sys.modules.pop("website_kit.patches.v0_3.refresh_footer_0_3_7", None)
		importlib.import_module("website_kit.patches.v0_3.refresh_footer_0_3_7").execute()
	finally:
		for name, module in saved.items():
			if module is None:
				sys.modules.pop(name, None)
			else:
				sys.modules[name] = module
	assert calls == ["clear_website_cache"]
