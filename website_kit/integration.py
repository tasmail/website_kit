"""What the kit offers to other apps through hooks (see `hooks.py`): today the brand colour for foss_booking."""

import frappe

from .theme import presets


def brand_colour():
	"""The primary colour of the kit theme as `#rrggbb` (the token validator accepts hex only; preset, overrides and custom base resolved), or None on any problem."""
	try:
		settings = frappe.get_cached_doc("Website Kit Settings")
		overrides = presets.parse_overrides(settings.token_overrides)
		return presets.resolve(settings.preset, overrides, settings.custom_base)["tokens"]["color-primary"]
	except Exception:
		return None
