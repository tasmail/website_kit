"""Partners: the contributions of `website_kit_partners` (read for the sitemap and llms.txt only), and the menu, which a partner never
changes (a partner app adds its menu entry as a Website Settings Top Bar Item)."""

import json
from types import SimpleNamespace

import pytest

from website_kit.pages import header


def row(label, url, parent=""):
	return SimpleNamespace(label=label, url=url, open_in_new_tab=0, parent_label=parent)


def partner(kit, path="/book", label="Online booking", name="p.fn"):
	kit.fake.hooks["website_kit_partners"] = [*kit.fake.hooks.get("website_kit_partners", []), name]
	kit.fake.attrs[name] = lambda lang: {"label": label, "path": path, "indexable": True}


def render(kit, lang="uk", rows=()):
	kit.fake.rows = list(rows)
	return kit.api._site_items(lang)


# ---- golden: the menu is the site's top bar, with or without a partner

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


@pytest.mark.parametrize("lang", ["uk", "en"])
def test_a_partner_adds_no_menu_item(kit, lang):
	partner(kit)
	assert render(kit, lang) == []
	assert json.dumps(render(kit, lang, RAW)) == json.dumps(GOLDEN)


def test_the_header_with_a_partner_is_byte_identical_to_the_header_without(kit):
	def html():
		return header.inner(
			lang="uk", published={"home", "about", "contact"}, other_available=True, site_items=render(kit, "uk", RAW),
			hide_login=False, brand_html="Shop", logo_url="",
		)  # fmt: skip

	plain = html()
	partner(kit)
	assert html() == plain and "/book" not in plain


# ---- the contributions: broken partners and hooks are ignored


def test_a_failing_partner_is_ignored_and_the_good_one_stays(kit):
	def boom(lang):
		raise RuntimeError("down")

	kit.fake.hooks["website_kit_partners"] = ["bad.fn", "missing.fn"]
	kit.fake.attrs["bad.fn"] = boom
	partner(kit)
	assert [item["path"] for item in kit.partners.contributions("uk")] == ["/book"]
	assert len(kit.fake.logged) == 2


@pytest.mark.parametrize(
	"value",
	[None, "text", [], {}, {"label": "X"}, {"path": "/book"}, {"label": "", "path": "/b"}, {"label": "X", "path": "book"},
	{"label": 1, "path": "/b"}, {"label": "X", "path": 5}, {"label": "X", "path": "//"}, {"label": "X", "path": "//evil.com"}, {"label": "X", "path": "/a?b=1"}, {"label": "X", "path": "/a#b"}, {"label": "X", "path": "/a\\b"}],
)  # fmt: skip
def test_an_invalid_contribution_is_ignored(kit, value):
	kit.fake.hooks["website_kit_partners"] = ["p.fn"]
	kit.fake.attrs["p.fn"] = lambda lang: value
	assert kit.partners.contributions("uk") == []


def test_a_broken_partner_is_logged_once_however_often_it_is_read(kit):
	kit.fake.hooks["website_kit_partners"] = ["bad.fn"]
	kit.fake.attrs["bad.fn"] = lambda lang: 1 / 0
	for _ in range(3):
		kit.partners.contributions("uk")
	assert len(kit.fake.logged) == 1


@pytest.mark.parametrize("path", ["//evil.com", "//", "/a\\b", "/a?b=1", "/a#b"])
def test_the_partner_module_itself_rejects_unsafe_paths(kit, path):
	partner(kit, path=path)
	assert kit.partners.contributions("uk") == []


def test_a_broken_hook_list_gives_no_contribution(kit):
	kit.fake.hooks["website_kit_partners"] = RuntimeError("hooks")
	assert kit.partners.contributions("uk") == []


def test_the_kit_offers_no_hook_to_a_partner():
	"""The kit reads `website_kit_partners`; it declares no hook of its own for other apps (no brand colour, no shell)."""
	import ast
	from pathlib import Path

	source = (Path(__file__).resolve().parent.parent / "website_kit" / "hooks.py").read_text(encoding="utf-8")
	names = {target.id for node in ast.parse(source).body if isinstance(node, ast.Assign) for target in node.targets}
	assert not {name for name in names if "booking" in name or "brand_colour" in name or "shell" in name}
	assert not (Path(__file__).resolve().parent.parent / "website_kit" / "integration.py").exists()
