"""The "Public website" switch: the field, its default, the patch and the places that read it (the bench tests do the rest)."""

import importlib
import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parent.parent / "website_kit"
SETTINGS = PKG / "website_kit/doctype/website_kit_settings"


def field():
	fields = json.loads((SETTINGS / "website_kit_settings.json").read_text(encoding="utf-8"))["fields"]
	return next(item for item in fields if item["fieldname"] == "public_website")


def test_the_switch_is_a_check_that_is_on_by_default_and_visible():
	item = field()
	assert item["fieldtype"] == "Check" and item["default"] == "1" and not item.get("hidden")
	order = json.loads((SETTINGS / "website_kit_settings.json").read_text(encoding="utf-8"))["field_order"]
	assert "public_website" in order


def load_patch(monkeypatch, stored):
	"""The patch module loaded against a stand-in `frappe` whose `tabSingles` holds `stored` rows for the switch."""
	calls = []
	db = types.SimpleNamespace(sql=lambda *args: stored, set_single_value=lambda *args: calls.append(args))
	stub = types.SimpleNamespace(db=db, clear_document_cache=lambda *args: calls.append(("cleared", *args)))
	monkeypatch.setitem(sys.modules, "frappe", stub)
	path = PKG / "patches/v0_3/public_website_0_3_9.py"
	spec = importlib.util.spec_from_file_location("public_website_patch", path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module, calls


def test_the_patch_stores_the_switch_as_on_where_nothing_is_stored(monkeypatch):
	module, calls = load_patch(monkeypatch, ())
	module.execute()
	assert ("Website Kit Settings", "public_website", 1) in calls


def test_the_patch_leaves_a_stored_value_alone(monkeypatch):
	module, calls = load_patch(monkeypatch, ((1,),))
	module.execute()
	assert calls == []


def test_the_patch_is_listed_for_this_release():
	lines = (PKG / "patches.txt").read_text(encoding="utf-8").splitlines()
	assert "website_kit.patches.v0_3.public_website_0_3_9" in lines


class FakeSite:
	"""A stand-in `frappe` for `pages/sync.py`: the single values, the saved Website Settings and the cache clears."""

	def __init__(self, switch=None, website="", builder="", marker=True):
		self.singles = {("Website Settings", "home_page"): website, ("Builder Settings", "home_page"): builder}
		self.stored_switch = switch  # None: no row in tabSingles
		state = {"_home": "set"} if marker else {}
		self.singles[("Website Kit Settings", "pages_state")] = json.dumps(state)
		self.cleared = 0
		self.queries = 0
		site = self
		self.db = types.SimpleNamespace(
			sql=self.sql,
			get_single_value=lambda doctype, field: site.singles.get((doctype, field)),
			set_single_value=lambda doctype, field, value: site.singles.__setitem__((doctype, field), value),
			exists=lambda *args: True,
		)

	def sql(self, query, doctype):
		self.queries += 1
		return [] if self.stored_switch is None else [(self.stored_switch,)]

	def home(self):
		return (self.singles[("Website Settings", "home_page")], self.singles[("Builder Settings", "home_page")])

	def state(self):
		return json.loads(self.singles[("Website Kit Settings", "pages_state")])


@pytest.fixture
def site(monkeypatch):
	"""`website_kit.pages.sync` imported against a stand-in `frappe`; the stand-in is `FakeSite`, set by `make`."""
	saved = {name: module for name, module in sys.modules.items() if name == "website_kit.pages.sync"}
	holder = types.SimpleNamespace(site=None)
	frappe = types.ModuleType("frappe")
	frappe.db = types.SimpleNamespace(
		sql=lambda *a: holder.site.sql(*a),
		get_single_value=lambda *a: holder.site.db.get_single_value(*a),
		set_single_value=lambda *a: holder.site.db.set_single_value(*a),
		exists=lambda *a: True,
	)
	frappe.get_installed_apps = lambda: ["builder"]
	frappe.clear_document_cache = lambda *a: None
	utils = types.ModuleType("frappe.website.utils")

	def clear_website_cache(path=None):
		holder.site.cleared += 1

	utils.clear_website_cache = clear_website_cache
	for name, module in (
		("frappe", frappe),
		("frappe.website", types.ModuleType("frappe.website")),
		("frappe.website.utils", utils),
	):
		monkeypatch.setitem(sys.modules, name, module)
	sys.modules.pop("website_kit.pages.sync", None)
	sync = importlib.import_module("website_kit.pages.sync")

	def make(**values):
		holder.site = FakeSite(**values)
		return sync, holder.site

	try:
		yield make
	finally:
		# The module bound to the stand-in must not stay behind, neither in `sys.modules` nor as an attribute of its package.
		sys.modules.pop("website_kit.pages.sync", None)
		sys.modules.update(saved)
		package = sys.modules.get("website_kit.pages")
		if "website_kit.pages.sync" in saved:
			package.sync = saved["website_kit.pages.sync"]
		elif package is not None and hasattr(package, "sync"):
			del package.sync


def test_a_switch_that_was_never_stored_counts_as_on(site):
	sync, fake = site(switch=None)
	assert sync.public_website_on() is True and fake.queries == 1  # read from tabSingles, not through get_single_value
	assert site(switch="0")[0].public_website_on() is False
	assert site(switch="1")[0].public_website_on() is True


def test_set_home_page_writes_nothing_while_the_switch_is_off(site):
	sync, fake = site(switch="0")
	assert sync.set_home_page() is None
	assert fake.home() == ("", "")
	sync, fake = site(switch="1")
	assert sync.set_home_page() == {"website_settings.home_page": "home", "builder_settings.home_page": "home"}
	assert fake.home() == ("home", "home")


def test_turning_it_off_clears_the_route_the_kit_wrote_and_clears_the_cache(site):
	sync, fake = site(switch="0", website="home", builder="home")
	assert sync.follow_switch() == {"website_settings.home_page": "", "builder_settings.home_page": ""}
	assert fake.home() == ("", "") and fake.cleared == 1
	assert "_home" not in fake.state()


def test_turning_it_on_writes_the_route_again_records_the_marker_and_clears_the_cache(site):
	sync, fake = site(switch="1", marker=False)
	assert sync.follow_switch()
	assert fake.home() == ("home", "home") and fake.cleared == 1
	assert fake.state()["_home"] == "set"


def test_a_page_of_the_customers_own_with_the_route_home_is_not_cleared(site):
	sync, fake = site(switch="0", website="home", builder="home", marker=False)  # the kit never wrote it
	assert sync.follow_switch() == {}
	assert fake.home() == ("home", "home") and fake.cleared == 0


def test_the_customers_own_values_are_never_cleared_even_with_the_marker(site):
	sync, fake = site(switch="0", website="shop", builder="my-home")
	assert sync.follow_switch() == {}
	assert fake.home() == ("shop", "my-home")


def test_a_change_of_the_switch_in_the_settings_follows_up_and_clears_the_cache():
	source = (SETTINGS / "website_kit_settings.py").read_text(encoding="utf-8")
	assert "sync.follow_switch()" in source and "switch_is_on(previous.public_website)" in source
	sync = (PKG / "pages/sync.py").read_text(encoding="utf-8")
	assert "clear_website_cache" in sync[sync.index("def follow_switch") :]
