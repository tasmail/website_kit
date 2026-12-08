"""The "Public website" switch: the field, its default, the patch and the places that read it (the bench tests do the rest)."""

import importlib.util
import json
import sys
import types
from pathlib import Path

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


def test_the_sync_reads_the_switch_before_it_writes_the_home_page():
	"""`set_home_page` (called by `sync`, so by `after_install`, `after_migrate` and the hourly job) must check the switch first."""
	source = (PKG / "pages/sync.py").read_text(encoding="utf-8")
	body = source[source.index("def set_home_page") : source.index("def clear_home_page")]
	assert body.index("public_website_on()") < body.index("home_page_changes(")


def test_a_change_of_the_switch_in_the_settings_follows_up_and_clears_the_cache():
	source = (SETTINGS / "website_kit_settings.py").read_text(encoding="utf-8")
	assert "sync.follow_switch()" in source and "switch_is_on(previous.public_website)" in source
	sync = (PKG / "pages/sync.py").read_text(encoding="utf-8")
	assert "clear_website_cache" in sync[sync.index("def follow_switch") :]
