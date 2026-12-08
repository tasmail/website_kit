"""Release 0.3.9: the "Public website" switch. A site that has the kit today shows the kit's home page at `/`, so the switch is stored
as on for it and nothing changes. A value that is already stored (the customer's choice) is never touched. Idempotent."""

import frappe

SETTINGS = "Website Kit Settings"


def execute():
	stored = frappe.db.sql("select 1 from `tabSingles` where doctype=%s and field='public_website'", SETTINGS)
	if not stored:
		frappe.db.set_single_value(SETTINGS, "public_website", 1)
		frappe.clear_document_cache(SETTINGS, SETTINGS)
