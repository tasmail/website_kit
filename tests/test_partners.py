"""Partners: the header item of `website_kit_partners`, and the colour the kit gives to foss_booking (`foss_booking_brand_colour`)."""

import importlib
import json
import sys
import types
from types import SimpleNamespace

import pytest

from website_kit.pages import header
from website_kit.theme import presets

UK = {"Online booking": "Запис онлайн"}


class Fake:
	"""A stand-in `frappe`: the hooks, the attributes they point to, the website settings and the kit settings."""

	def __init__(self):
		self.hooks, self.attrs, self.rows, self.logged = {}, {}, [], []
		self.settings = SimpleNamespace(preset="clear", token_overrides="", custom_base="")

	def get_hooks(self, name):
		value = self.hooks.get(name, [])
		if isinstance(value, Exception):
			raise value
		return value

	def get_attr(self, dotted):
		return self.attrs[dotted]

	def translate(self, text, lang=None, *args, **kwargs):
		return UK.get(text, text) if lang == "uk" else text

	def get_cached_doc(self, name):
		if isinstance(self.settings, Exception):
			raise self.settings
		return self.settings


@pytest.fixture
def kit():
	"""`jinja_api`, `partners` and `integration` imported against a stand-in `frappe`; everything is put back after."""
	saved = {name: module for name, module in sys.modules.items() if name.split(".")[0] in ("frappe", "website_kit")}
	fake = Fake()
	frappe = types.ModuleType("frappe")
	frappe.local = SimpleNamespace()
	frappe._ = fake.translate
	frappe.utils = types.ModuleType("frappe.utils")
	frappe.get_installed_apps = list
	frappe.get_hooks = fake.get_hooks
	frappe.get_attr = fake.get_attr
	frappe.get_cached_doc = fake.get_cached_doc
	frappe.get_website_settings = lambda key: fake.rows
	frappe.log_error = lambda **kwargs: fake.logged.append(kwargs)
	for name in [name for name in saved if name.startswith("website_kit.") and name != "website_kit.pages"]:
		sys.modules.pop(name)
	sys.modules["frappe"] = frappe
	sys.modules["frappe.utils"] = frappe.utils
	try:
		api = importlib.import_module("website_kit.jinja_api")
		api_shop = importlib.import_module("website_kit.shop")
		api_shop.visible_menu = lambda items: items
		yield SimpleNamespace(
			fake=fake, api=api, partners=importlib.import_module("website_kit.partners"),
			integration=importlib.import_module("website_kit.integration"),
		)  # fmt: skip
	finally:
		for name in [name for name in sys.modules if name.split(".")[0] in ("frappe", "website_kit")]:
			sys.modules.pop(name)
		sys.modules.update(saved)
		package = sys.modules["website_kit"]
		for name in [
			*saved,
			"website_kit.jinja_api",
			"website_kit.shop",
			"website_kit.partners",
			"website_kit.integration",
		]:
			child = name.removeprefix("website_kit.")
			if name.startswith("website_kit.") and "." not in child:
				if name in saved:
					setattr(package, child, saved[name])
				elif hasattr(package, child):
					delattr(package, child)


def row(label, url, parent=""):
	return SimpleNamespace(label=label, url=url, open_in_new_tab=0, parent_label=parent)


def partner(kit, path="/book", label="Online booking", name="p.fn"):
	kit.fake.hooks["website_kit_partners"] = [*kit.fake.hooks.get("website_kit_partners", []), name]
	kit.fake.attrs[name] = lambda lang: {"label": label, "path": path, "indexable": True, "embed": "/book/embed.js"}


def render(kit, lang="uk", rows=()):
	kit.fake.rows = list(rows)
	return kit.api._site_items(lang)


# ---- golden: without a partner nothing changes

RAW = [row("Blog", "/blog"), row("Docs", "/docs"), row("Guide", "/docs/guide", "Docs")]
GOLDEN = [
	{"label": "Blog", "url": "/blog", "new_tab": False, "children": []},
	{
		"label": "Docs",
		"url": "/docs",
		"new_tab": False,
		"children": [{"label": "Guide", "url": "/docs/guide", "new_tab": False}],
	},
]


@pytest.mark.parametrize("hooks", [{}, {"website_kit_partners": []}, {"website_kit_partners": RuntimeError("x")}])
def test_no_partner_site_items_are_exactly_the_old_ones(kit, hooks):
	kit.fake.hooks.update(hooks)
	assert json.dumps(render(kit, "en", RAW)) == json.dumps(GOLDEN)


def test_no_partner_header_is_byte_identical(kit):
	def html(items):
		return header.inner(
			lang="en", published={"home", "about", "contact"}, other_available=True, site_items=items,
			hide_login=False, brand_html="Shop", logo_url="",
		)  # fmt: skip

	assert html(render(kit, "en", RAW)) == html(GOLDEN)


# ---- the partner item


def test_one_partner_gives_exactly_one_item_with_the_language_link(kit):
	partner(kit)
	assert render(kit, "en", RAW)[2:] == [
		{"label": "Online booking", "url": "/book?lang=en", "new_tab": False, "children": []}
	]
	assert render(kit, "uk")[-1] == {"label": "Запис онлайн", "url": "/book?lang=uk", "new_tab": False, "children": []}


def test_the_item_reaches_the_header_once(kit):
	partner(kit)
	html = header.inner(
		lang="uk", published={"home"}, other_available=False, site_items=render(kit, "uk"),
		hide_login=False, brand_html="X", logo_url="",
	)  # fmt: skip
	plain = header.inner(
		lang="uk", published={"home"}, other_available=False,
		site_items=[{"label": "Blog", "url": "/blog?lang=uk", "new_tab": False, "children": []}],
		hide_login=False, brand_html="X", logo_url="",
	)  # fmt: skip
	# the same number of links as any other item (the header repeats its menu for the narrow screen), not a duplicate
	assert html.count('href="/book?lang=uk"') == plain.count('href="/blog?lang=uk"') >= 1 and "Запис онлайн" in html


@pytest.mark.parametrize("url", ["/book", "book", "/book/", "/Book?x=1", "/book#a"])
def test_a_hand_added_item_for_the_same_path_gives_no_second_link(kit, url):
	partner(kit)
	items = render(kit, "uk", [row("Запис", url)])
	assert [i["label"] for i in items] == ["Запис"]


def test_a_hand_added_child_item_also_counts(kit):
	partner(kit)
	items = render(kit, "uk", [row("More", "/more"), row("Book", "/book", "More")])
	assert len(items) == 1


def test_an_unrelated_item_does_not_hide_the_partner(kit):
	partner(kit)
	assert [i["url"] for i in render(kit, "uk", [row("Blog", "/blog")])] == ["/blog", "/book?lang=uk"]


def test_two_partners_with_one_path_give_one_item(kit):
	partner(kit, name="a.fn")
	partner(kit, name="b.fn")
	assert len(render(kit, "uk")) == 1


# ---- broken partners and hooks are ignored


def test_a_failing_partner_is_ignored_and_the_good_one_stays(kit):
	def boom(lang):
		raise RuntimeError("down")

	kit.fake.hooks["website_kit_partners"] = ["bad.fn", "missing.fn"]
	kit.fake.attrs["bad.fn"] = boom
	partner(kit)
	assert [i["url"] for i in render(kit, "uk")] == ["/book?lang=uk"]
	assert len(kit.fake.logged) == 2


@pytest.mark.parametrize(
	"value",
	[None, "text", [], {}, {"label": "X"}, {"path": "/book"}, {"label": "", "path": "/b"}, {"label": "X", "path": "book"},
	{"label": 1, "path": "/b"}, {"label": "X", "path": 5}, {"label": "X", "path": "//"}, {"label": "X", "path": "//evil.com"}, {"label": "X", "path": "/a?b=1"}, {"label": "X", "path": "/a#b"}, {"label": "X", "path": "/a\\b"}],
)  # fmt: skip
def test_an_invalid_contribution_is_ignored(kit, value):
	kit.fake.hooks["website_kit_partners"] = ["p.fn"]
	kit.fake.attrs["p.fn"] = lambda lang: value
	assert render(kit, "uk") == []


def test_a_broken_partner_is_logged_once_however_often_the_page_renders(kit):
	kit.fake.hooks["website_kit_partners"] = ["bad.fn"]
	kit.fake.attrs["bad.fn"] = lambda lang: 1 / 0
	for _ in range(3):
		render(kit, "uk")
	assert len(kit.fake.logged) == 1


@pytest.mark.parametrize("path", ["//evil.com", "//", "/a\\b", "/a?b=1", "/a#b"])
def test_the_partner_module_itself_rejects_unsafe_paths(kit, path):
	partner(kit, path=path)
	assert kit.partners.contributions("uk") == []


def test_a_broken_hook_list_gives_no_item(kit):
	kit.fake.hooks["website_kit_partners"] = RuntimeError("hooks")
	assert kit.partners.contributions("uk") == []


def test_an_unsafe_path_is_never_a_link(kit):
	partner(kit, path="/x\\y")
	assert render(kit, "uk") == []


# ---- the colour provider


@pytest.mark.parametrize("name", presets.PRESET_NAMES)
def test_every_preset_gives_its_primary_colour(kit, name):
	kit.fake.settings = SimpleNamespace(preset=name, token_overrides="", custom_base="")
	expected = presets.resolve(name)["tokens"]["color-primary"]
	assert kit.integration.brand_colour() == expected and expected.startswith("#")


def test_custom_uses_its_base_and_overrides_win(kit):
	kit.fake.settings = SimpleNamespace(preset="custom", token_overrides="", custom_base=presets.PRESET_NAMES[-1])
	assert kit.integration.brand_colour() == presets.resolve(presets.PRESET_NAMES[-1])["tokens"]["color-primary"]
	kit.fake.settings = SimpleNamespace(
		preset="custom", token_overrides='{"tokens": {"color-primary": "#1D4ED8"}, "variants": {}}', custom_base=""
	)
	assert kit.integration.brand_colour() == "#1d4ed8"


@pytest.mark.parametrize(
	"settings",
	[
		RuntimeError("no doc"),
		SimpleNamespace(preset="nope", token_overrides="", custom_base=""),
		SimpleNamespace(preset="clear", token_overrides="{not json", custom_base=""),
		SimpleNamespace(preset="custom", token_overrides="", custom_base="nope"),
		SimpleNamespace(preset="clear", token_overrides='{"tokens": {"color-primary": "red"}}', custom_base=""),
		SimpleNamespace(preset="clear", token_overrides='{"tokens": {"color-primary": "#abc"}}', custom_base=""),
	],
)
def test_any_problem_gives_none(kit, settings):
	kit.fake.settings = settings
	assert kit.integration.brand_colour() is None
