"""The header and the footer are the same markup on every page: a Builder page (blocks that call the kit functions), the stock
Navbar and Footer web templates (shop, product, cart, quotations, login, booking pages) and the not-found page.

`golden/shared_shell_0_3_7.json` holds the HTML of both, rendered by the code of 0.3.7 with `rendered()` below. The test renders the
Builder block tree and the stock template for the same site data and compares them with each other and with the golden file; a
change of the shared markup is a new golden file, made on purpose."""

import html
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment

from website_kit.pages import sections
from website_kit.pages.content import LANGUAGES

TEMPLATES = Path(__file__).resolve().parent.parent / "website_kit" / "website_kit" / "web_template"
GOLDEN = Path(__file__).with_name("golden") / "shared_shell_0_3_7.json"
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


def site(kit, lang, footer_items=()):
	"""The fixed site data of the golden file, with the request in `lang`."""
	frappe = kit.api.frappe
	frappe.local.lang = lang
	frappe.local.site = "shop.example"
	frappe.db.exists = lambda *args: False  # no Builder page: the menu is the site's own items
	rows = {"top_bar_items": TOP, "footer_items": list(footer_items)}
	frappe.get_website_settings = lambda key: rows.get(key, "")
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
