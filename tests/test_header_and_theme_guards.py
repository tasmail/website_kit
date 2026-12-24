"""Guards for the stock-theme change and the header menu: each one fails when the thing it names is taken out."""

import re
from pathlib import Path

from website_kit import __version__

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "website_kit"
BASE_CSS = (PKG / "public/css/wk.css").read_text(encoding="utf-8")
HEADER_SRC = (PKG / "pages/header.py").read_text(encoding="utf-8")
NAVBAR = (PKG / "website_kit/web_template/wk_navbar/wk_navbar.html").read_text(encoding="utf-8")


def version_tuple(text):
	return tuple(int(part) for part in text.split("."))


def test_the_release_that_moves_sites_to_the_stock_theme_is_at_least_0_3_0():
	assert version_tuple(__version__) >= (0, 3, 0)


def test_the_patch_is_listed_and_runs_after_the_models_sync():
	lines = [line.split("#")[0].strip() for line in (PKG / "patches.txt").read_text(encoding="utf-8").splitlines()]
	post = lines[lines.index("[post_model_sync]") :]
	assert "website_kit.patches.v0_3.use_stock_website_theme" in post


def test_the_header_menu_is_a_native_disclosure_not_a_checkbox():
	assert "wk-header__toggle" not in BASE_CSS and "wk-header__toggle" not in NAVBAR
	assert "<details" in HEADER_SRC and "<summary" in HEADER_SRC and "checkbox" not in HEADER_SRC


def test_the_menu_is_collapsed_on_narrow_screens_and_open_on_wide_ones():
	assert re.search(r"\.wk-header__menu\s*\{\s*display:\s*none", BASE_CSS), "the disclosure is hidden on wide screens"
	narrow = BASE_CSS[BASE_CSS.index("@media (max-width: 48em)") :]
	assert re.search(r"\.wk-header__menu\s*\{[^}]*display:\s*block", narrow), "the disclosure shows on narrow screens"
	assert re.search(r"\.wk-header__nav--wide\s*\{[^}]*display:\s*none", narrow), (
		"the wide menu goes away on narrow screens"
	)
	assert re.search(r"\.wk-header__nav--narrow\s*\{[^}]*display:\s*flex", BASE_CSS), (
		"the menu inside the open disclosure"
	)
	assert re.search(r"\.wk-header__burger\s*\{[^}]*list-style:\s*none", BASE_CSS)
	assert "::-webkit-details-marker" in BASE_CSS, "no default triangle"
	assert re.search(r"\.wk-header__burger\s*\{[^}]*block-size:\s*44px", BASE_CSS) or re.search(
		r"\.wk-header__burger\s*\{[^}]*min-block-size:\s*44px", BASE_CSS
	)


def test_primary_buttons_give_visible_feedback_on_hover_and_focus():
	rules = re.findall(r"\.btn-primary:hover,\s*\.btn-primary:focus\s*\{([^}]*)\}", BASE_CSS)
	assert any("filter" in body for body in rules)
	shop = (PKG / "public/css/wk-shop.css").read_text(encoding="utf-8")
	assert re.search(r"\.wk-shop \.btn-primary:hover[^{]*\{[^}]*filter", shop)


def test_inputs_have_a_visible_focus_ring():
	assert re.search(r"\.form-control:focus\s*\{[^}]*outline:\s*max\(2px", BASE_CSS)


def root_block(css):
	for block in re.findall(r"(?m)^:root\s*\{([^}]*)\}", css):
		if "--text-muted" in block:
			return block
	return ""


def test_frappe_design_variables_follow_the_tokens_on_every_kit_page_not_only_the_shop():
	"""Login, update-password, the 404 page and the breadcrumb read `--text-muted` and `--gray-*` too: the remap is on `:root`."""
	block = root_block(BASE_CSS)
	assert block, "no :root block that remaps Frappe's variables in wk.css"
	for variable in (
		"--text-muted",
		"--text-light",
		"--text-color",
		"--heading-color",
		"--gray-500",
		"--gray-600",
		"--gray-800",
		"--border-color",
		"--bg-color",
		"--card-bg",
		"--primary",
	):
		assert re.search(rf"{variable}:\s*var\(--wk-", block), variable
	shop = (PKG / "public/css/wk-shop.css").read_text(encoding="utf-8")
	assert not root_block(shop) and not re.search(r"body\.wk-shop\s*\{[^}]*--gray-", shop)


def test_bootstraps_important_muted_utility_follows_the_token_on_every_kit_page():
	assert re.search(r"(?m)^\.text-muted\s*\{\s*color:\s*var\(--wk-color-muted\)\s*!important", BASE_CSS)


def test_the_focus_ring_beats_webshops_outline_none():
	"""Webshop's `.btn:focus { outline: none }` and Bootstrap's focus shadows would hide the ring; the keyboard ring is `!important`."""
	rule = re.search(r"(?m)^:focus-visible\s*\{([^}]*)\}", BASE_CSS)
	assert rule and re.search(r"outline:\s*max\(2px[^;]*!important", rule.group(1))
	assert re.search(r"outline-offset:\s*2px", rule.group(1))


def test_the_grid_and_list_toggles_are_touch_sized():
	shop = (PKG / "public/css/wk-shop.css").read_text(encoding="utf-8")
	touch = re.search(r"@media \(max-width: 48em\), \(pointer: coarse\)\s*\{(.*?)\n\}", shop, re.S)
	assert touch, "no touch-size media query in wk-shop.css"
	rule = re.search(r"\.wk-shop \.toggle-container \.btn[^{]*\{([^}]*)\}", touch.group(1))
	assert rule and "min-block-size: 44px" in rule.group(1) and "min-inline-size: 44px" in rule.group(1)


def test_the_current_breadcrumb_follows_the_muted_token():
	"""Frappe compiles `.breadcrumb-item.active` to a constant colour (4.17:1 on white), so a variable remap does not reach it."""
	assert re.search(r"(?m)^\.breadcrumb-item\.active\s*\{\s*color:\s*var\(--wk-color-muted\)", BASE_CSS)


def test_the_login_card_follows_the_card_token():
	"""login.bundle.css paints `.page-card` with a literal `#fff`; under the dark preset that left light text on white."""
	rule = re.search(r"\.for-login \.page-card,[^{]*\{([^}]*)\}", BASE_CSS)
	assert rule and "background-color: var(--wk-card-bg)" in rule.group(1)
	for page in ("for-forgot", "for-login-with-email-link", "for-signup", "for-email-login"):
		assert f".{page} .page-card" in BASE_CSS


def test_the_primary_button_text_beats_frappes_btn_btn_primary_rule():
	"""Frappe's `.btn.btn-primary { color: var(--neutral) }` (white) outranks a bare `.btn-primary` and left white text on a light
	primary of the dark preset (the 404 page's "Back to Home", 2.2:1)."""
	rule = re.search(r"(?m)^\.btn-primary,\n\.btn\.btn-primary,[^{]*\{([^}]*)\}", BASE_CSS)
	assert rule and "color: var(--wk-color-primary-contrast)" in rule.group(1)


def test_frappe_16_pages_get_the_top_margin_of_frappe_15_back():
	"""Frappe 16 renders `<main class="container">` without Frappe 15's `my-4`: the cart and booking headings sat against the header.
	The rule matches only that markup and leaves the pages of the kit shell alone."""
	rule = re.search(r"(?m)^body:not\(\.wk-shell\) main\.container:not\(\.my-4\) \{([^}]*)\}", BASE_CSS)
	assert rule and rule.group(1).strip() == "margin-top: 1.5rem;"  # Bootstrap's my-4
