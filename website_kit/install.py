"""Install and migrate hooks. Both are idempotent and need no Company, no user and no network."""

import frappe

from . import apply as kit_apply
from .pages import sync as pages_sync
from .theme import presets

SETTINGS = kit_apply.SETTINGS


def after_install() -> dict:
	"""Seed the defaults on the first install of a site, then apply; returns what changed (empty on a repeat).

	A site whose settings were applied before (`kit_version` is set) keeps its preset, overrides, brand name and search
	engine choice: a re-install never overwrites customer data. A failure of the theme step is logged, never raised: the
	app stays installed and the next migrate or save applies the theme again.
	"""
	try:
		settings = frappe.get_doc(SETTINGS)
		if settings.kit_version:
			changes = kit_apply.apply(settings)
		else:
			settings.preset = presets.DEFAULT_PRESET
			settings.allow_search_engines = 0
			settings.save(ignore_permissions=True)  # on_update applies the settings
			changes = {"seeded": presets.DEFAULT_PRESET}
	except Exception:
		frappe.log_error(title="Website Kit: the theme could not be applied at install")
		return {"error": "apply failed, see the Error Log"}
	return {**changes, **write_pages()}


def write_pages() -> dict:
	"""Write the standard pages (needs Builder; a failure is logged and never stops the install, migrate or app install)."""
	try:
		changes = pages_sync.sync()
		print(
			f"Website Kit: standard pages synced, {len(changes)} change(s): {changes or 'nothing to write'}"
		)  # visible in the migrate log
		return changes
	except Exception:
		frappe.log_error(title="Website Kit: the standard pages could not be written")
		return {"pages": "failed, see the Error Log"}


def heal() -> None:
	"""Hourly job: bring a site whose pages were not synced by the running release up to date (policy 5.8, same as a migrate).

	Press moves a site to a new bench WITHOUT `bench migrate` when only pages, templates or CSS changed ("Pull"), so nothing syncs.
	The check is one read of the recorded state; the work runs once per release.
	"""
	from . import __version__
	from .pages import policy

	try:
		if not policy.sync_is_stale(pages_sync._load_state(), __version__):
			return
		kit_apply.apply()
		write_pages()
	except Exception:
		frappe.log_error(title="Website Kit: the hourly refresh of the pages failed")


def after_app_install(app_name=None) -> None:
	"""Hook `after_app_install`: Builder installed after the kit brings the pages in; so does foss_booking (its online booking page)."""
	if app_name in ("builder", "foss_booking"):
		write_pages()


def after_migrate() -> None:
	"""Re-apply after a migrate so that a new kit release reaches the site's file. Stored tokens and CSS stay as they are.

	A failure (bad stored overrides, a busy lock, a disk error) is logged and never aborts `bench migrate`; the previous
	good file stays in place. Custom CSS that a stricter rule of the new release rejects is never edited or deleted: `apply`
	stops serving it (the preset without Custom CSS) and says so in `css_notes` on the settings page.
	"""
	try:
		from . import shop

		if shop.shop_installed():
			shop.ensure_tag_fields()  # DDL: done here so that loading samples never commits halfway
	except Exception:
		frappe.log_error(title="Website Kit: the sample tag fields could not be created")
	try:
		kit_apply.apply()
		kit_apply.discard_draft()  # a draft was compiled by the rules of the release before the migrate
	except Exception:
		frappe.log_error(title="Website Kit: the theme could not be applied after migrate, the previous file is kept")
	write_pages()
