"""Contributions of other apps to the site, read from the hook `website_kit_partners`.

A partner app (for example foss_booking) declares `website_kit_partners = "dotted.path.to.function"`; the function takes the
language (`uk` or `en`) and returns `{"label", "path", ...}` or None. Nothing here imports a partner, and a broken partner never
reaches a public page: it is logged and skipped. With no partner the result is an empty list and the kit behaves as before.
"""

import frappe

HOOK = "website_kit_partners"


def contributions(lang) -> list[dict]:
	"""The valid contributions for `lang`: dicts with a non-empty text `label` and a `path` that starts with a slash."""
	try:
		hooks = frappe.get_hooks(HOOK) or []
	except Exception:
		frappe.log_error(title="Website Kit: partner hooks failed")
		return []
	found = []
	for dotted in hooks:
		try:
			item = frappe.get_attr(dotted)(lang)
		except Exception:
			frappe.log_error(title=f"Website Kit: partner {dotted} failed")
			continue
		if not isinstance(item, dict):
			continue
		label, path = item.get("label"), item.get("path")
		if isinstance(label, str) and label.strip() and isinstance(path, str) and path.startswith("/"):
			found.append(item)
	return found
