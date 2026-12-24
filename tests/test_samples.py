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


def test_the_group_follows_the_site_language_and_the_unit_is_the_stock_unit_whatever_the_language():
	assert samples.group_name("uk") == samples.group_name("uk-UA") == "Зразки"
	for lang in ("en", "de", "", None):
		assert samples.group_name(lang) == "Sample", lang
	assert samples.UOM == "Nos" and not hasattr(samples, "uom_name")


def test_the_unit_is_tagged_like_every_other_record_the_kit_creates():
	"""A unit made for the samples (the site had no "Nos") must be removed with them; the source lists UOM among the tagged doctypes."""
	source = (ROOT / "website_kit/shop.py").read_text(encoding="utf-8")
	assert re.search(r'TAGGED = \((?=[^)]*"UOM")', source)
	assert "samples.UOM" in source and '"stock_uom": "Nos"' not in source


PHONE_RULES = [  # the whole phone block of the cart: (selector, declarations)
	(".row", "margin-inline: 0"),
	('.row > [class*="col-"]', "padding-inline: 0"),
	(".frappe-card", "padding: 1rem !important"),
	(".cart-table .cart-item-image", "margin-inline-end: 0.75rem !important; min-inline-size: 56px; inline-size: 56px"),
	(".cart-table .cart-item-image img", "max-block-size: 56px"),
	(".cart-table td .d-flex", "flex-wrap: wrap"),
	(".cart-table .cart-items textarea", "inline-size: 100%; min-inline-size: 0"),
	(".cart-table tr > :first-child", "inline-size: 65% !important"),
	(".cart-table tfoot th:empty", "display: none"),
	(".cart-table tfoot th", "white-space: nowrap"),
]


def test_the_cart_fits_a_phone_screen_and_only_below_576_px():
	"""The stock cart row (a 100 px picture, the title, the notes field, a quantity cell that does not wrap) and the total row were wider
	than a 375 px screen (scrollWidth 446 from 320 to 414 px). Webshop's bundle scopes its cart rules under `#page-cart`, and an id
	selector outranks any class selector, so a rule without `#page-cart` is dead on the real page (the picture stayed 100 px wide and the
	table 10 to 25 px wider than the card). Every rule is in one `max-width: 575.98px` block, so a tablet and a desktop keep the stock
	layout."""
	css = re.sub(
		r"/\*.*?\*/", "", (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8"), flags=re.S
	)
	block = re.search(r"@media \(max-width: 575\.98px\) \{(.*?)\n\}", css, flags=re.S)
	assert block, "no phone block"
	rules = [
		(m.group(1).strip(), m.group(2).strip().rstrip(";"))
		for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", block.group(1))
	]
	prefix = ".wk-shop #page-cart .cart-container "
	assert [(selector, body) for selector, body in rules] == [
		(prefix + sel_tail, body) for sel_tail, body in PHONE_RULES
	]
	assert "cart-container" not in css.replace(block.group(0), ""), "a cart rule outside the phone block"


LIST_PHONE_RULES = [  # the whole phone block of the list view: (selector, declarations)
	(".wk-shop .list-row > .list-image + div > div:first-child", "flex-wrap: wrap"),
	(
		".wk-shop .list-row .cart-action-container",
		"flex: 1 1 100%; max-inline-size: 100%; flex-wrap: wrap; justify-content: flex-end; margin-block-start: 0.5rem",
	),
]


def test_the_product_list_fits_a_phone_screen_and_only_below_769_px():
	"""A signed-in customer sees Webshop's cart buttons in the list view (at least 135 px each, "Go to Cart" and a count once the item is
	in the cart) in a column of about 65 px beside the name, so the page was 447 px wide at 375 px (uk) and 421 px (en), and still
	wider than the screen up to 768 px. Below 769 px the action cell gets a line of its own under the name and may wrap; the buttons
	stay visible (no `display` or `visibility` rule), and the desktop keeps the stock row."""
	css = re.sub(
		r"/\*.*?\*/", "", (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8"), flags=re.S
	)
	block = re.search(r"@media \(max-width: 48em\) \{((?:(?!\n\}).)*cart-action-container.*?)\n\}", css, flags=re.S)
	assert block, "no phone block for the list"
	rules = [
		(m.group(1).strip(), m.group(2).strip().rstrip(";"))
		for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", block.group(1))
	]
	assert rules == LIST_PHONE_RULES
	assert not re.search(r"cart-action-container|btn-add-to-cart-list|go-to-cart", css.replace(block.group(0), "")), (
		"outside the block"
	)
	assert not re.search(r"display|visibility", block.group(1)), "the buttons must stay visible"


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


RENTAL_PHONE_RULES = [  # the whole phone block of the rental box of a product page: (selector, declarations)
	(".wk-shop .product-container .product-details", "max-inline-size: 100% !important"),
	(".wk-shop .fb-shell.fb-tiers", "grid-template-columns: minmax(0, 1fr)"),
	(".wk-shop .fb-shell .fb-tier", "flex-flow: row wrap; justify-content: space-between"),
	(".wk-shop .fb-shell .fb-tier-name,\n\t.wk-shop .fb-shell .fb-tier-price", "white-space: nowrap"),
	(".wk-shop .fb-shell .fb-when-row", "grid-template-columns: minmax(0, 1fr)"),
]


def test_the_rental_box_fits_a_phone_screen_and_only_below_576_px():
	"""Webshop's `.product-container .product-details { max-width: 90% !important }` (below 790px) left the rental box and the price tiles
	32 px short of the card at 375 px, and the date field showed "О...". The booking sheet is linked after this one, so its `.fb-shell`
	rules (one class less) must be outranked with the `.wk-shop` prefix; the rules sit in one `max-width: 575.98px` block after the
	cart's, so a tablet and a desktop keep the stock layout."""
	css = re.sub(
		r"/\*.*?\*/", "", (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8"), flags=re.S
	)
	block = re.search(r"@media \(max-width: 575\.98px\) \{((?:(?!\n\}).)*product-details.*?)\n\}", css, flags=re.S)
	assert block, "no phone block for the rental box"
	rules = [
		(m.group(1).strip(), m.group(2).strip().rstrip(";"))
		for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", block.group(1))
	]
	assert rules == RENTAL_PHONE_RULES
	outside = css.replace(block.group(0), "")
	assert not re.search(r"fb-tier|fb-when|product-details", outside), "a rental rule outside the block"


PRODUCT_PHONE_RULES = [  # the whole phone block of the product page: (selector, declarations)
	(
		".wk-shop .product-container .item-cart .btn-add-to-cart",
		"inline-size: auto; max-inline-size: 100%; white-space: normal",
	),
	(".wk-shop .product-price .formatted-price", "display: inline-block"),
]


def test_the_product_page_fits_a_phone_screen_and_only_below_576_px():
	"""Webshop's `.product-container .item-cart .w-30-40 { width: 40% }` cut the label of "Add to Cart" to its first two words at 375
	px, and the price in brackets broke inside the brackets. The button takes the width of its label (it wraps only when the label is
	longer than the card). The price is `inline-block`, not `nowrap`: it moves to the next line as a whole, and a long unit still wraps
	inside the line instead of sticking out of the card at 320 px. The selector of the button has one class more than Webshop's."""
	css = re.sub(
		r"/\*.*?\*/", "", (ROOT / "website_kit/public/css/wk-shop.css").read_text(encoding="utf-8"), flags=re.S
	)
	block = re.search(r"@media \(max-width: 575\.98px\) \{((?:(?!\n\}).)*btn-add-to-cart.*?)\n\}", css, flags=re.S)
	assert block, "no phone block for the product page"
	rules = [
		(m.group(1).strip(), m.group(2).strip().rstrip(";"))
		for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", block.group(1))
	]
	assert rules == PRODUCT_PHONE_RULES
	# On a wider screen the button is only kept from being narrower than its label (a longer label was cut off at its end).
	wide = "@media (min-width: 576px) {\n\t.wk-shop .product-container .item-cart .btn-add-to-cart { min-inline-size: max-content; }\n}"
	assert wide in css
	outside = css.replace(block.group(0), "").replace(wide, "")
	assert not re.search(r"btn-add-to-cart\s*\{|formatted-price", outside), "a product rule outside the blocks"
	assert "nowrap" not in block.group(1), "the price must not be forced onto one line"
