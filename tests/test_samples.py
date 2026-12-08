"""Sample products, their drawings and the shop menu rule (pure parts)."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from website_kit import samples, shop_menu

ROOT = Path(__file__).resolve().parent.parent
KINDS = {entry[1] for entry in samples.ITEMS}


def test_there_are_ten_distinct_items_with_both_languages():
	assert len(samples.ITEMS) == 10
	assert len({entry[0] for entry in samples.ITEMS}) == 10
	assert len({samples.item_code(entry[0]) for entry in samples.ITEMS}) == 10
	for entry in samples.ITEMS:
		assert set(entry[6]) == {"en", "uk"} and entry[5] > 0
		assert re.search(r"[а-яіїє]", entry[6]["uk"][0], re.I)


def test_text_follows_the_language_with_english_fallback():
	entry = samples.ITEMS[0]
	assert samples.text_for(entry, "uk") == entry[6]["uk"]
	assert samples.text_for(entry, "uk-UA") == entry[6]["uk"]
	assert samples.text_for(entry, "de") == entry[6]["en"]
	assert samples.text_for(entry, "") == entry[6]["en"]


@pytest.mark.parametrize("entry", samples.ITEMS, ids=[e[0] for e in samples.ITEMS])
def test_every_drawing_is_a_small_self_contained_svg(entry):
	svg = samples.svg_for(entry, "en")
	root = ET.fromstring(svg)  # well-formed
	assert root.tag.endswith("svg")
	assert len(svg.encode()) < 2500
	for forbidden in ("http://", "https://", "<script", "<image", "href", "xlink", "url(", "@import", "javascript:"):
		assert forbidden not in svg.replace('xmlns="http://www.w3.org/2000/svg"', ""), forbidden
	assert "<title>" in svg


def test_drawings_differ_and_the_label_is_escaped():
	assert len({samples.svg_for(entry) for entry in samples.ITEMS}) == 10
	assert "&lt;b&gt;" in samples.illustration("mug", "#fff", "#000", "#ccc", "<b>")
	assert "<title>" not in samples.illustration("mug", "#fff", "#000", "#ccc")
	assert {entry[1] for entry in samples.ITEMS} == KINDS and len(KINDS) == 10


def test_file_names_share_one_prefix():
	assert all(samples.file_name(entry[0]).startswith(samples.FILE_PREFIX) for entry in samples.ITEMS)


def test_the_menu_hides_only_the_shop_entry_while_the_shop_is_empty():
	items = [
		{"label": "Home", "url": "/"},
		{"label": "Shop", "url": "/all-products"},
		{"label": "About", "url": "/about"},
	]
	assert [i["label"] for i in shop_menu.visible_items(items, False)] == ["Home", "About"]
	assert shop_menu.visible_items(items, True) == items
	assert shop_menu.visible_items(None, False) == []
	assert shop_menu.is_shop_entry({"url": "/all-products/"})
	assert shop_menu.is_shop_entry(type("Row", (), {"url": "/all-products"})())
	assert not shop_menu.is_shop_entry({"url": "/products"}) and not shop_menu.is_shop_entry({})


def test_the_shop_entry_is_matched_by_path_whatever_the_spelling():
	for url in (
		"/all-products",
		"/all-products/",
		"all-products",
		"/All-Products?x=1",
		"https://shop.example.com/all-products#top",
		"/uk/all-products",
	):
		assert shop_menu.is_shop_entry({"url": url}), url
	assert shop_menu.is_shop_entry({"route": "all-products"})
	for url in ("/all-products-old", "/products", "https://all-products.example.com/", ""):
		assert not shop_menu.is_shop_entry({"url": url}), url


def test_the_shop_stylesheet_is_scoped_to_the_shop_pages():
	"""Every rule is under the body class `wk-shop`, which the kit adds only on the Webshop pages, so no other page is restyled."""
	css = (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8")
	body = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
	blocks = [block for block in re.findall(r"([^{}]+)\{", body) if not block.strip().startswith("@media")]
	selectors = [s.strip() for block in blocks for s in block.split(",")]
	assert selectors and all(s.startswith((".wk-shop ", "body.wk-shop")) for s in selectors), selectors
	assert "url(" not in body and "@import" not in body and "@font-face" not in body
	# the variable remap moved to wk.css (`:root`): the shop sheet does not repeat it
	assert "--gray-800" not in body and "--text-muted" not in body


def test_group_and_unit_names_follow_the_site_language():
	assert (samples.group_name("uk"), samples.uom_name("uk")) == ("Зразки", "шт")
	assert (samples.group_name("uk-UA"), samples.uom_name("uk-UA")) == ("Зразки", "шт")
	for lang in ("en", "de", "", None):
		assert (samples.group_name(lang), samples.uom_name(lang)) == ("Sample", "Nos"), lang


def test_the_unit_is_tagged_like_every_other_record_the_kit_creates():
	"""A "шт" unit made for the samples must be removed with them; the source lists UOM among the tagged doctypes."""
	source = (ROOT / "website_kit/shop.py").read_text(encoding="utf-8")
	assert re.search(r'TAGGED = \((?=[^)]*"UOM")', source)
	assert "samples.uom_name" in source and '"stock_uom": "Nos"' not in source


def test_the_cart_fits_a_phone_screen_and_only_below_576_px():
	"""The stock cart row (a 100 px picture, the title, the notes field, a quantity cell that does not wrap) and the total row were wider
	than a 375 px screen (scrollWidth 446 from 320 to 414 px). The rules that remove the gutters and let the row wrap are in a
	`max-width: 575.98px` block, so a tablet and a desktop keep the stock layout."""
	css = re.sub(
		r"/\*.*?\*/", "", (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8"), flags=re.S
	)
	block = re.search(r"@media \(max-width: 575\.98px\) \{(.*?)\n\}", css, flags=re.S)
	assert block, "no phone block"
	rules = block.group(1)
	for needle in (
		".wk-shop .cart-container .row { margin-inline: 0; }",
		'.wk-shop .cart-container .row > [class*="col-"] { padding-inline: 0; }',
		".wk-shop .cart-container .frappe-card { padding: 1rem !important; }",
		".wk-shop .cart-container .cart-table td .d-flex { flex-wrap: wrap; }",
		".wk-shop .cart-container .cart-table .cart-items textarea { inline-size: 100%; min-inline-size: 0; }",
	):
		assert needle in rules, needle
	assert "cart-container" not in css.replace(block.group(0), ""), "a cart rule outside the phone block"


def test_the_shop_link_colour_does_not_reach_the_header_and_footer():
	"""`.wk-shop a:not(.btn)` outranks `.wk-menu__link` and `.wk-footer a`, so the menu turned blue on shop pages (and the footer
	link unreadable on a dark footer); the link colour is scoped to the page content."""
	css = (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8")
	assert not re.search(r"(?m)^\.wk-shop a:not\(\.btn\)", css)
	assert re.search(
		r"(?m)^\.wk-shop \.page-content-wrapper a:not\(\.btn\)\s*\{\s*color:\s*var\(--wk-color-link\)", css
	)


def test_an_empty_product_container_does_not_get_the_card_look():
	"""Webshop prints an empty `.product-container` below a product without specifications, custom content or reviews."""
	css = (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8")
	rule = re.search(r"\.wk-shop \.product-container:not\(:has\(\.product-page-content > \*\)\)\s*\{([^}]*)\}", css)
	assert rule and "border: 0" in rule.group(1) and "box-shadow: none" in rule.group(1)
	card = css.index(".wk-shop .list-row,\n.wk-shop .product-container")
	assert card < css.index(rule.group(0)), "the plain rule must come after the card rule to win"


def test_a_form_field_of_the_shop_has_a_border_a_focus_ring_and_a_select_has_its_arrow():
	"""Frappe's `.form-control` has no border and the fill was the page colour (white on white); a select is `appearance: none` there
	and the website draws no arrow, so it looked like an empty box."""
	css = (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8")
	rule = re.search(r"(?m)^\.wk-shop \.form-control,\n\.wk-shop #search-box \{([^}]*)\}", css)
	assert rule
	body = rule.group(1)
	assert "border: var(--wk-border-width) solid var(--wk-color-border);" in body
	assert "background-color: var(--wk-color-bg);" in body and not re.search(r"(?m)^\s*background:", body)
	assert re.search(
		r"\.wk-shop \.form-control:focus,\n\.wk-shop #search-box:focus \{ border-color: var\(--wk-color-accent\); \}",
		css,
	)
	assert re.search(r"(?m)^\.wk-shop select\.form-control \{ appearance: auto; \}", css)
