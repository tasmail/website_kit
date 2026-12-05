"""Release 0.3.6 drops the Online booking page that 0.3.5 wrote on a site with the booking app (`wk-booking-uk` at `/online-booking`,
`wk-booking-en` at `/en/online-booking`): the booking app now shows its own pages with the site's header and footer and adds its menu
entry as a Website Settings Top Bar Item. A page the kit wrote and nobody edited since (its `modified` is still the one the kit
recorded) is deleted. An edited page is kept but unpublished (it still calls `wk_booking_embed`, which no longer exists, so it would
render an error page) and named in the note of the settings page, so the owner can delete it. The kit's record of both pages is
dropped. Then the usual refresh of a release runs. Idempotent."""

import json

import frappe

from website_kit.pages import policy, sync

NAMES = ("wk-booking-uk", "wk-booking-en")
NOTE = "{name}: the Online booking page is no longer part of the kit. It was edited, so it was kept but unpublished; delete it if it is not needed."


def remove_pages() -> dict:
	"""`{page: "deleted" | "kept"}` for the pages that existed (a kept page is unpublished); the state entries of both are dropped."""
	if not sync.builder_ready():
		return {}
	state = sync._load_state()
	done, notes = {}, []
	for name in NAMES:
		entry = state.pop(f"{sync.PAGE}:{name}", None)
		if not frappe.db.exists(sync.PAGE, name):
			continue
		recorded = str(entry.get("modified") or "") if isinstance(entry, dict) else ""
		if recorded and sync._modified(sync.PAGE, name) == recorded:
			frappe.delete_doc(sync.PAGE, name, ignore_permissions=True)
			done[name] = "deleted"
		else:
			frappe.db.set_value(sync.PAGE, name, "published", 0, update_modified=False)
			notes.append(NOTE.format(name=name))
			done[name] = "kept"
			frappe.logger("website_kit").info(f"{name}: edited Online booking page kept, unpublished")
	sync._save(sync.STATE_FIELD, json.dumps(state, sort_keys=True))
	if notes:
		sync._save(
			sync.NOTE_FIELD, policy.merge_notes(frappe.db.get_single_value(sync.SETTINGS, sync.NOTE_FIELD), notes)
		)
	return done


def execute():
	from frappe.website.utils import clear_website_cache

	from website_kit import install

	print(f"Website Kit: Online booking page {remove_pages() or 'not present'}")  # visible in the migrate log
	install.after_migrate()
	clear_website_cache()
