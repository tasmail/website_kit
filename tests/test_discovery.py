"""The partner page in the sitemap and in llms.txt: every condition, and nothing at all without a partner."""

import importlib
from types import SimpleNamespace

import pytest

SITEMAP = {"route": "sitemap.xml", "links": [{"loc": "https://shop.example/about", "lastmod": None}]}
CLOSED = "User-agent: *\nDisallow: /\n"
SERVICE = "User-agent: *\nDisallow: /login\nDisallow: /me\n"


def setup(kit, *, partner="indexable", allow=True, robots=""):
	"""partner: None (no hook), `indexable`, `hidden` (indexable false) or `broken`."""
	kit.fake.settings = SimpleNamespace(allow_search_engines=int(allow), brand_name="Shop")
	kit.fake.robots = robots
	kit.fake.hooks.clear()
	if partner:
		kit.fake.hooks["website_kit_partners"] = ["p.fn"]

		def fn(lang):
			if partner == "broken":
				raise RuntimeError("down")
			return {
				"label": "Online booking",
				"path": "/book",
				"indexable": partner == "indexable",
				"embed": "/book/embed.js",
			}

		kit.fake.attrs["p.fn"] = fn


def links(kit):
	return kit.discovery.sitemap_context(dict(SITEMAP)).get("links")


BOOK = {"loc": "https://shop.example/book", "lastmod": "2026-12-04"}


def test_every_condition_is_needed_for_the_sitemap_entry(kit):
	setup(kit)
	assert links(kit) == [*SITEMAP["links"], BOOK]
	for case in (
		{"partner": None},
		{"partner": "hidden"},
		{"partner": "broken"},
		{"allow": False},
		{"robots": CLOSED},
		{"robots": "User-agent: *\nDisallow: /book\n"},
	):
		setup(kit, **case)
		assert links(kit) is None, case


def test_other_robots_rules_do_not_hide_the_entry(kit):
	setup(kit, robots=SERVICE)
	assert links(kit) == [*SITEMAP["links"], BOOK]


def test_without_a_partner_the_sitemap_context_is_untouched(kit):
	"""Nothing is returned, so Frappe renders exactly the links of the stock sitemap."""
	setup(kit, partner=None)
	assert kit.discovery.sitemap_context(dict(SITEMAP)) == {}
	kit.fake.settings = None  # even without settings
	assert kit.discovery.sitemap_context(dict(SITEMAP)) == {}


@pytest.mark.parametrize("route", ["", "about", "sitemap", "llms.txt", None])
def test_another_page_never_reads_the_partners(kit, route):
	setup(kit)
	reads = []
	kit.api.frappe.get_hooks = lambda name: reads.append(name) or []
	assert kit.discovery.sitemap_context({"route": route, "links": []}) == {}
	assert reads == []


def test_the_route_may_carry_slashes(kit):
	setup(kit)
	assert kit.discovery.sitemap_context({"route": "/sitemap.xml/", "links": []})["links"] == [BOOK]


def test_a_link_the_sitemap_already_has_is_not_repeated(kit):
	setup(kit)
	context = {"route": "sitemap.xml", "links": [{"loc": "https://shop.example/book", "lastmod": "2026-01-01"}]}
	assert kit.discovery.sitemap_context(context) == {}


def test_the_stock_links_are_not_changed_in_place(kit):
	setup(kit)
	context = dict(SITEMAP)
	kit.discovery.sitemap_context(context)
	assert context["links"] == SITEMAP["links"] and len(SITEMAP["links"]) == 1


def test_a_path_with_special_characters_is_quoted(kit):
	setup(kit)
	kit.fake.attrs["p.fn"] = lambda lang: {"label": "x", "path": "/rés ervation", "indexable": True}
	assert (
		kit.discovery.sitemap_context(dict(SITEMAP))["links"][-1]["loc"] == "https://shop.example/r%C3%A9s%20ervation"
	)


def test_a_failure_while_reading_the_site_gives_no_entry_and_never_raises(kit):
	setup(kit)

	def boom(*args):
		raise RuntimeError("database")

	kit.api.frappe.db.get_single_value = boom
	assert kit.discovery.sitemap_context(dict(SITEMAP)) == {} and kit.discovery.pages() == []
	assert len(kit.fake.logged) == 1
	kit.discovery.pages()
	assert len(kit.fake.logged) == 1, "logged once"


# ---- llms.txt


def test_llms_text_has_the_title_and_the_link(kit):
	text = kit.discovery.llms_text("Shop & Co", [{"label": "Online booking", "path": "/book"}])
	assert (
		text
		== "# Shop & Co\n\n> Shop & Co: online booking.\n\n## Pages\n\n- [Online booking](https://shop.example/book)\n"
	)


def llms(kit):
	module = importlib.import_module("website_kit.www.llms")
	return module.get_context({})


def test_llms_txt_is_served_only_with_all_the_conditions(kit):
	setup(kit)
	assert "[Online booking](https://shop.example/book)" in llms(kit)["llms_text"]
	for case in ({"partner": None}, {"partner": "hidden"}, {"partner": "broken"}, {"allow": False}, {"robots": CLOSED}):
		setup(kit, **case)
		with pytest.raises(kit.api.frappe.PageDoesNotExistError):
			llms(kit)


def test_the_llms_page_is_not_cached_and_not_wrapped(kit):
	module = importlib.import_module("website_kit.www.llms")
	assert module.no_cache == 1 and module.base_template_path == "www/llms.txt"
