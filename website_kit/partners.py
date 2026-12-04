"""Contributions of other apps to the site, read from the hook `website_kit_partners`.

A partner app (for example foss_booking) declares `website_kit_partners = "dotted.path.to.function"`; the function takes the
language (`uk` or `en`) and returns `{"label", "path", ...}` or None. Nothing here imports a partner, and a broken partner never
reaches a public page: it is logged and skipped. With no partner the result is an empty list and the kit behaves as before.
"""

import frappe

HOOK = "website_kit_partners"
_logged = set()


def _log_once(title) -> None:
	"""A broken partner fails on every uncached render; the Error Log gets one entry per problem and process."""
	if title not in _logged:
		_logged.add(title)
		frappe.log_error(title=title)


def _valid_path(path) -> bool:
	"""A same-site path: one leading slash (not `//host`), no backslash, no query or anchor (the kit adds `?lang=`)."""
	return (
		isinstance(path, str)
		and path.startswith("/")
		and not path.startswith("//")
		and not any(c in path for c in "\\?#")
	)


def contributions(lang) -> list[dict]:
	"""The valid contributions for `lang`: dicts with a non-empty text `label` and a same-site `path`."""
	try:
		hooks = frappe.get_hooks(HOOK) or []
	except Exception:
		_log_once("Website Kit: partner hooks failed")
		return []
	found = []
	for dotted in hooks:
		try:
			item = frappe.get_attr(dotted)(lang)
		except Exception:
			_log_once(f"Website Kit: partner {dotted} failed")
			continue
		if not isinstance(item, dict):
			continue
		label, path = item.get("label"), item.get("path")
		if isinstance(label, str) and label.strip() and _valid_path(path):
			found.append(item)
	return found
