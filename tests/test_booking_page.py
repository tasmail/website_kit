"""The online booking page: written only on a site with foss_booking, outside the content lock, with its own pinned hash."""

import json

import pytest

from website_kit import contenthash
from website_kit.pages import content, header, specs

# The shipped booking page (both languages). Changing the page changes this value: update it together with the version.
BOOKING_HASH = {"wk-booking-uk": "1940c3e4d55e1164", "wk-booking-en": "d1a639b3acd1244d"}


def partner(kit, embed="/book/embed.js", path="/book", name="p.fn"):
	kit.fake.hooks["website_kit_partners"] = [name]
	kit.fake.attrs[name] = lambda lang: {"label": "Online booking", "path": path, "indexable": True, "embed": embed}


def test_the_booking_page_is_not_part_of_the_content_lock():
	names = {spec["name"] for spec in specs.all_specs()}
	assert not {name for name in names if "booking" in name}
	assert specs.BOOKING_KEY not in specs.PAGE_KEYS
	assert not any(name.startswith("Builder Page:wk-booking") for name in contenthash.parts())


def test_the_booking_page_has_its_own_pinned_hash():
	assert {spec["name"]: spec["hash"] for spec in specs.booking_specs()} == BOOKING_HASH


def test_the_booking_page_is_noindex_published_uncached_and_in_each_language():
	by_lang = {spec["lang"]: spec["fields"] for spec in specs.booking_specs()}
	assert set(by_lang) == {"uk", "en"}
	for lang, fields in by_lang.items():
		assert fields["route"] == content.ROUTES["booking"][lang]
		assert fields["published"] == 1 and fields["disable_indexing"] == 1 and fields["language"] == lang
		assert fields["page_data_script"].strip(), "a page with a data script is never page-cached"
		assert f"wk_booking_embed({lang!r})" in fields["blocks"]
		assert fields["client_scripts"] == []
	assert by_lang["uk"]["route"] == "online-booking" and by_lang["en"]["route"] == "en/online-booking"


def test_the_standard_pages_are_unchanged_by_the_booking_page():
	assert [spec["key"] for spec in specs.page_specs()] == [k for k in specs.PAGE_KEYS for _ in content.LANGUAGES]
	assert all(spec["fields"]["disable_indexing"] == (spec["key"] == "privacy") for spec in specs.page_specs())


def test_the_booking_page_is_not_in_the_menu():
	for lang in content.LANGUAGES:
		items = header.kit_items(content.TEXT[lang], lang, set(header.KIT_KEYS))
		assert content.URLS["booking"][lang] not in [item["url"] for item in items]
	tree = json.dumps([spec["fields"]["block"] for spec in specs.component_specs()])
	assert "online-booking" not in tree


# ---- which site gets the page


def sync_module(kit, installed, route="", has_settings=True):
	import importlib
	import sys
	from types import SimpleNamespace

	frappe = sys.modules["frappe"]
	frappe.get_installed_apps = lambda: ["frappe", *(["foss_booking"] if installed else [])]
	frappe.db = SimpleNamespace(exists=lambda *a: has_settings, get_single_value=lambda *a: route)
	return importlib.import_module("website_kit.pages.sync")


def test_a_site_without_foss_booking_gets_no_booking_page(kit):
	assert sync_module(kit, installed=False, route="x").booking_specs() == []


def test_a_site_with_foss_booking_gets_both_pages(kit):
	assert [s["name"] for s in sync_module(kit, installed=True).booking_specs()] == ["wk-booking-uk", "wk-booking-en"]


@pytest.mark.parametrize(
	("route", "left"),
	[
		("online-booking", ["wk-booking-en"]),
		("/en/online-booking/", ["wk-booking-uk"]),
		("book", ["wk-booking-uk", "wk-booking-en"]),
	],
)
def test_a_language_at_the_public_route_of_the_booking_pages_is_skipped(kit, route, left):
	assert [s["name"] for s in sync_module(kit, installed=True, route=route).booking_specs()] == left


def test_without_booking_settings_nothing_is_skipped(kit):
	assert len(sync_module(kit, installed=True, route="online-booking", has_settings=False).booking_specs()) == 2


# ---- wk_booking_embed


def test_a_partner_gives_the_script_and_a_link_for_a_browser_without_scripts(kit):
	partner(kit)
	html = kit.api.wk_booking_embed("uk")
	assert html == (
		'<script src="/book/embed.js" data-lang="uk"></script>'
		'<noscript><a href="/book?lang=uk">Відкрити сторінку запису</a></noscript>'
	)
	assert 'data-lang="en"' in kit.api.wk_booking_embed("en") and "Open the booking page" in kit.api.wk_booking_embed(
		"en"
	)


def test_the_public_route_of_the_partner_is_used_not_a_literal(kit):
	partner(kit, embed="/reserve/embed.js", path="/reserve")
	assert 'src="/reserve/embed.js"' in kit.api.wk_booking_embed(
		"en"
	) and 'href="/reserve?lang=en"' in kit.api.wk_booking_embed("en")


@pytest.mark.parametrize("hooks", [{}, {"website_kit_partners": []}, {"website_kit_partners": RuntimeError("x")}])
def test_without_a_partner_the_page_says_that_booking_is_closed(kit, hooks):
	kit.fake.hooks.update(hooks)
	assert kit.api.wk_booking_embed("en") == f'<p style="margin:0">{content.TEXT["en"]["booking_closed"]}</p>'
	assert content.TEXT["uk"]["booking_closed"] in kit.api.wk_booking_embed("uk")
	assert "<script" not in kit.api.wk_booking_embed("uk")


@pytest.mark.parametrize("embed", [None, "", "//evil.com/x.js", "https://evil.com/x.js", "/x.js?a=1", "/a\\b.js", 5])
def test_an_unusable_embed_path_is_never_written_into_a_script_tag(kit, embed):
	partner(kit, embed=embed)
	assert "<script" not in kit.api.wk_booking_embed("uk")


def test_a_failing_partner_gives_the_closed_note(kit):
	kit.fake.hooks["website_kit_partners"] = ["bad.fn"]
	kit.fake.attrs["bad.fn"] = lambda lang: 1 / 0
	assert content.TEXT["uk"]["booking_closed"] in kit.api.wk_booking_embed("uk")


def test_a_path_with_markup_is_escaped(kit):
	partner(kit, embed="/b/embed.js", path='/b"><i>')
	assert "<i>" not in kit.api.wk_booking_embed("uk")
