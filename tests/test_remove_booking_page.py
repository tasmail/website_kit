"""The patch that removes the Online booking page of 0.3.5 (`remove_booking_page_0_3_6`), run against a stand-in database: an unedited
page is deleted, an edited or unrecorded one is kept but unpublished (it calls a Jinja function that no longer exists), and a repeat
changes nothing. The bench test in `test_pages_and_contact.py` runs the same patch on a real site with Builder."""

import importlib
import json
import sys
from types import SimpleNamespace

UK, EN = "wk-booking-uk", "wk-booking-en"


class Database:
	def __init__(self, pages, state):
		self.pages = {name: dict(values) for name, values in pages.items()}
		self.single = {"pages_state": json.dumps(state), "pages_note": ""}
		self.writes = []

	def exists(self, doctype, name=None):
		return True if doctype == "DocType" else name in self.pages

	def get_value(self, doctype, name, field):
		return self.pages[name][field]

	def set_value(self, doctype, name, field, value, update_modified=True):
		self.writes.append((name, field, value, update_modified))
		self.pages[name][field] = value

	def get_single_value(self, doctype, field):
		return self.single.get(field)

	def set_single_value(self, doctype, field, value):
		self.single[field] = value

	def delete_doc(self, doctype, name, ignore_permissions=False):
		del self.pages[name]


def run(kit, pages, state):
	frappe = sys.modules["frappe"]  # the stand-in of the `kit` fixture; the fixture puts everything back after the test
	db = Database(pages, state)
	frappe.db = db
	frappe.delete_doc = db.delete_doc
	frappe.get_installed_apps = lambda: ["builder"]
	frappe.clear_document_cache = lambda *args: None
	frappe.logger = lambda *args: SimpleNamespace(info=lambda *args: None)
	patch = importlib.import_module("website_kit.patches.v0_3.remove_booking_page_0_3_6")
	return patch, db


def page(modified):
	return {"modified": modified, "published": 1}


def recorded(**names):
	return {f"Builder Page:{name}": {"hash": "x", "modified": modified} for name, modified in names.items()}


def test_an_unedited_page_is_deleted_and_an_edited_page_is_unpublished(kit):
	state = {**recorded(**{UK: "t1", EN: "t1"}), "Builder Page:wk-home-uk": {"hash": "h", "modified": "t0"}}
	patch, db = run(kit, {UK: page("t1"), EN: page("t2")}, state)
	assert patch.remove_pages() == {UK: "deleted", EN: "kept"}
	assert UK not in db.pages and db.pages[EN] == {"modified": "t2", "published": 0}
	assert db.writes == [(EN, "published", 0, False)]
	assert json.loads(db.single["pages_state"]) == {"Builder Page:wk-home-uk": {"hash": "h", "modified": "t0"}}
	assert (
		db.single["pages_note"].startswith(f"{EN}: the Online booking page")
		and "unpublished" in db.single["pages_note"]
	)
	assert UK not in db.single["pages_note"]
	note = db.single["pages_note"]
	assert patch.remove_pages() == {EN: "kept"} and db.single["pages_note"] == note and db.pages[EN]["published"] == 0


def test_a_page_the_kit_did_not_record_is_kept_unpublished(kit):
	patch, db = run(kit, {UK: page("t1")}, {})
	assert patch.remove_pages() == {UK: "kept"} and db.pages[UK]["published"] == 0


def test_without_the_pages_nothing_is_written_but_the_old_state(kit):
	patch, db = run(kit, {}, recorded(**{UK: "t1"}))
	assert patch.remove_pages() == {} and json.loads(db.single["pages_state"]) == {} and db.writes == []
