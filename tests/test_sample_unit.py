"""The unit of a sample product: the stock unit "Nos" in the data, shown in the visitor's language on the product page.

Webshop's `item_add_to_cart.html` prints `product_info.uom` without `_()`, so on a Ukrainian site a sample showed "/ Nos" (or "/ шт" only
because the kit used to create a unit named in the site language). The kit translates the value in `update_website_context`, with its
own context, so ERPNext's translation of "Nos" in the Desk stays as it is.
"""

import importlib
import sys
from types import SimpleNamespace

from website_kit import samples, stockpage

ROWS = {("Nos", stockpage.UNIT_CONTEXT): "шт", ("Nos", None): "Пп"}  # the kit's row, and ERPNext's own translation


def runtime(kit):
	"""`website_kit.runtime` against the stand-in `frappe`, whose `_` looks a text up the way Frappe does (context row first)."""
	frappe = sys.modules["frappe"]
	frappe._ = lambda text, lang=None, context=None: ROWS.get((text, context)) or ROWS.get((text, None)) or text
	return importlib.import_module("website_kit.runtime")


def page(uom, sample=1, **extra):
	info = {"uom": uom, "price": {}}
	return {"doctype": "Website Item", samples.TAG_FIELD: sample, "shopping_cart": {"product_info": info}, **extra}


def test_a_sample_product_shows_the_unit_in_the_visitor_language(kit):
	context = page("Nos")
	runtime(kit).translate_sample_unit(context)
	assert context["shopping_cart"]["product_info"]["uom"] == "шт"


def test_the_row_has_its_own_context_so_the_desk_keeps_the_translation_of_erpnext(kit):
	frappe = sys.modules["frappe"]
	runtime(kit)
	assert frappe._("Nos") == "Пп" and frappe._("Nos", context=stockpage.UNIT_CONTEXT) == "шт"


def test_a_product_that_is_not_a_sample_is_left_alone(kit):
	context = page("Nos", sample=0)
	runtime(kit).translate_sample_unit(context)
	assert context["shopping_cart"]["product_info"]["uom"] == "Nos"
	context = page("Nos")
	del context[samples.TAG_FIELD]
	runtime(kit).translate_sample_unit(context)
	assert context["shopping_cart"]["product_info"]["uom"] == "Nos"


def test_a_unit_without_a_translation_stays_as_it_is(kit):
	context = page("Box")
	runtime(kit).translate_sample_unit(context)
	assert context["shopping_cart"]["product_info"]["uom"] == "Box"


def test_a_page_without_product_data_or_unit_does_not_fail(kit):
	module = runtime(kit)
	for context in (
		{samples.TAG_FIELD: 1},
		{samples.TAG_FIELD: 1, "shopping_cart": {}},
		{samples.TAG_FIELD: 1, "shopping_cart": {"product_info": {}}},
		{samples.TAG_FIELD: 1, "shopping_cart": {"product_info": {"uom": None}}},
		{samples.TAG_FIELD: 1, "shopping_cart": None},
	):
		module.translate_sample_unit(context)


def test_the_hook_translates_on_a_shop_page_and_nowhere_else(kit):
	module = runtime(kit)
	frappe = sys.modules["frappe"]
	frappe.session = SimpleNamespace(user="Guest")
	frappe.local.lang = "uk"
	kit.fake.settings = SimpleNamespace(
		allow_search_engines=0, draft_file_url="", theme_file_url="", theme_hash="", safe_file_url="", brand_name="Shop"
	)
	module._shop_enabled = lambda: True
	shop_page = page("Nos", route="p/mug")
	module.update_website_context(shop_page)
	assert shop_page["shopping_cart"]["product_info"]["uom"] == "шт"
	module._shop_enabled = lambda: False  # Webshop off or not installed: no shop page, nothing to translate
	other = page("Nos", route="p/mug")
	module.update_website_context(other)
	assert other["shopping_cart"]["product_info"]["uom"] == "Nos"


def test_the_login_page_title_is_translated_and_no_other_title_is_touched(kit):
	"""Frappe's login page sets `title` to the English word "Login" after the page is built, and the hook runs later."""
	module = runtime(kit)
	frappe = sys.modules["frappe"]
	frappe.session = SimpleNamespace(user="Guest")
	frappe.local.lang = "uk"
	frappe._ = lambda text, lang=None, context=None: {"Login": "Увійти"}.get(text, text)
	kit.fake.settings = SimpleNamespace(
		allow_search_engines=0, draft_file_url="", theme_file_url="", theme_hash="", safe_file_url="", brand_name="Shop"
	)
	module._shop_enabled = lambda: False
	login = {"route": "login", "title": "Login"}
	module.update_website_context(login)
	assert login["title"] == "Увійти"
	for context in (
		{"route": "about", "title": "Login"},
		{"route": "user/login", "title": "Login"},
		{"route": "login-help", "title": "Login"},
		{"route": "login", "title": "Sign in"},
		{"route": "login", "title": "Login page"},
		{"route": "login", "title": "Shop - Login"},  # Website Settings title_prefix is set: the title is left as it is
		{"route": "login"},
	):
		before = dict(context)
		module.update_website_context(context)
		assert context.get("title") == before.get("title")
