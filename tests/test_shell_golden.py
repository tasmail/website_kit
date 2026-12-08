"""The markup the kit emits for the header, the footer, the contact facts, the contact form and the privacy paragraph is the markup
of release 0.3.5 with one change only: every inline `style=` became a class of `wk.css` (`STYLE_TO_CLASS`), so a page with a strict
Content Security Policy (no inline styles) shows it as before.

`golden/shell_0_3_5.json` was rendered by the code of 0.3.5 (main 3737b7e) with `rendered()` below and is never regenerated: a
change of this markup is a change of the mapping or a new golden file, made on purpose."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

from website_kit.pages import footer, header, markup
from website_kit.pages.content import TEXT

GOLDEN = Path(__file__).with_name("golden") / "shell_0_3_5.json"
CSS = Path(__file__).resolve().parent.parent / "website_kit" / "public" / "css" / "wk.css"
INFO = {"email": "hello@shop.example", "phone": "+38 (044) 123-45-67", "address": "Kyiv\nKhreshchatyk 1"}
ROWS = [
	SimpleNamespace(label="Blog", url="/blog", open_in_new_tab=0, parent_label=""),
	SimpleNamespace(label="Docs", url="/docs", open_in_new_tab=1, parent_label=""),
	SimpleNamespace(label="Guide", url="/docs/guide", open_in_new_tab=0, parent_label="Docs"),
]
GAP_2 = "display:grid;gap:calc(var(--wk-space-unit) * 2)"
# Applied in this order (the card and the fallback block before the bare grid of the form).
STYLE_TO_CLASS = (
	(' style="text-decoration:underline"', ' class="wk-contact__link"'),
	(
		'<ul style="list-style:none;margin:0;padding:0;display:grid;gap:var(--wk-space-unit)">',
		'<ul class="wk-contact__list">',
	),
	(f'<div class="wk-card" style="{GAP_2}">', '<div class="wk-card wk-contact__stack">'),
	(f'<div data-wk-contact-fallback style="{GAP_2}">', '<div data-wk-contact-fallback class="wk-contact__stack">'),
	(f' style="{GAP_2}">', ' class="wk-contact__stack">'),
	(
		'<div style="display:grid;gap:calc(var(--wk-space-unit) * 1.5)">',
		'<div class="wk-contact__stack wk-contact__stack--tight">',
	),
	(
		'<label style="display:grid;gap:calc(var(--wk-space-unit) / 2);font-weight:600">',
		'<label class="wk-contact__label">',
	),
	('<div style="position:absolute;inset-inline-start:-10000px"', '<div class="wk-contact__trap"'),
	('<p style="margin:0;font-size:.9em">', '<p class="wk-contact__flush wk-contact__small">'),
	(' style="margin:0"', ' class="wk-contact__flush"'),
)


def rendered(kit) -> dict:
	"""Every piece of shell markup, in both languages, for one fixed set of site data (no partner app)."""
	kit.fake.rows = ROWS
	kit.api.contact.form_state = lambda: SimpleNamespace(render=True)
	out = {}
	for lang in ("uk", "en"):
		text = TEXT[lang]
		out[f"header_{lang}"] = header.inner(
			lang=lang, published={"home", "about", "contact"}, other_available=True,
			site_items=kit.api._site_items(lang), hide_login=False, brand_html="Shop &amp; Co",
			logo_url="/files/logo.png", switch_url=header.switch_target("/about", lang, {"about", "en/about"}),
		)  # fmt: skip
		facts = markup.contact_list(text, INFO, "footer")
		out[f"footer_{lang}"] = footer.inner(lang=lang, brand_html="Shop &amp; Co", facts_html=facts)
		out[f"facts_card_{lang}"] = markup.contact_list(text, INFO, "card")
		out[f"facts_empty_{lang}"] = markup.contact_list(text, {}, "card")
		out[f"aside_{lang}"] = markup.contact_aside(text, INFO)
		out[f"fallback_{lang}"] = markup.fallback(text, INFO)
		out[f"form_{lang}"] = markup.contact_form(text, "/privacy" if lang == "uk" else "/en/privacy")
		out[f"form_no_privacy_{lang}"] = markup.contact_form(text, "")
		out[f"captcha_{lang}"] = kit.api.wk_privacy_captcha(lang)
	return out


# 0.3.9: the account link leads to `/account`, which decides per request (docs/pages.md); nothing else of the markup changed.
ACCOUNT_LINK = ('href="/login?redirect-to=/me"', 'href="/account"')


def to_classes(html) -> str:
	for before, after in STYLE_TO_CLASS:
		html = html.replace(before, after)
	return html.replace(*ACCOUNT_LINK)


def test_the_shell_markup_is_the_old_one_with_classes_for_the_inline_styles(kit):
	golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
	now = rendered(kit)
	assert sorted(now) == sorted(golden)
	for name, html in golden.items():
		assert now[name] == to_classes(html), name
	# The header and the footer links never carried a style: byte-identical (the account link apart).
	for name in ("header_uk", "header_en"):
		assert now[name] == golden[name].replace(*ACCOUNT_LINK), name
	assert any("style=" in html for html in golden.values()), "the golden file must hold the old markup"


def test_no_inline_style_is_left(kit):
	for name, html in rendered(kit).items():
		assert "style=" not in html, name


def test_every_class_of_the_mapping_is_styled_in_wk_css():
	css = CSS.read_text(encoding="utf-8")
	values = [value for _, after in STYLE_TO_CLASS for value in re.findall(r'class="([^"]+)"', after)]
	classes = {name for value in values for name in value.split()} - {"wk-card"}
	for name in classes:
		assert re.search(rf"^\.{re.escape(name)} \{{", css, re.M), name
