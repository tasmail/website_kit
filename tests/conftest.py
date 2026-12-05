import importlib
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

import website_kit  # noqa: F401  imported first, so that the fixture below always has a package to put back

sys.path.insert(0, str(Path(__file__).resolve().parent))

UK = {"Online booking": "Запис онлайн"}


class Fake:
	"""A stand-in `frappe`: the hooks, the attributes they point to, the website settings and the kit settings."""

	def __init__(self):
		self.hooks, self.attrs, self.rows, self.logged, self.robots = {}, {}, [], [], ""
		self.settings = SimpleNamespace(preset="clear", token_overrides="", custom_base="")

	def get_hooks(self, name):
		value = self.hooks.get(name, [])
		if isinstance(value, Exception):
			raise value
		return value

	def get_attr(self, dotted):
		return self.attrs[dotted]

	def translate(self, text, lang=None, *args, **kwargs):
		return UK.get(text, text) if lang == "uk" else text

	def get_cached_doc(self, name):
		if isinstance(self.settings, Exception):
			raise self.settings
		return self.settings


@pytest.fixture
def kit():
	"""`jinja_api`, `partners` and `discovery` imported against a stand-in `frappe`; everything is put back after."""
	saved = {name: module for name, module in sys.modules.items() if name.split(".")[0] in ("frappe", "website_kit")}
	fake = Fake()
	frappe = types.ModuleType("frappe")
	frappe.local = SimpleNamespace()
	frappe._ = fake.translate
	frappe.utils = types.ModuleType("frappe.utils")
	frappe.utils.get_url = lambda uri="": "https://shop.example" + ("/" + uri.lstrip("/") if uri else "")
	frappe.utils.nowdate = lambda: "2026-12-04"
	frappe.db = SimpleNamespace(get_single_value=lambda *args: fake.robots)
	frappe.PageDoesNotExistError = type("PageDoesNotExistError", (Exception,), {})
	frappe.get_installed_apps = list
	frappe.get_hooks = fake.get_hooks
	frappe.get_attr = fake.get_attr
	frappe.get_cached_doc = fake.get_cached_doc
	frappe.get_website_settings = lambda key: fake.rows
	frappe.log_error = lambda **kwargs: fake.logged.append(kwargs)
	for name in [name for name in saved if name.startswith("website_kit.") and name != "website_kit.pages"]:
		sys.modules.pop(name)
	sys.modules["frappe"] = frappe
	sys.modules["frappe.utils"] = frappe.utils
	try:
		api = importlib.import_module("website_kit.jinja_api")
		api_shop = importlib.import_module("website_kit.shop")
		api_shop.visible_menu = lambda items: items
		yield SimpleNamespace(
			fake=fake, api=api, partners=importlib.import_module("website_kit.partners"),
			discovery=importlib.import_module("website_kit.discovery"),
		)  # fmt: skip
	finally:
		imported = [name for name in sys.modules if name.split(".")[0] in ("frappe", "website_kit")]
		for name in imported:
			sys.modules.pop(name)
		sys.modules.update(saved)
		# A submodule imported against the stand-in must not stay behind as an attribute of its package (`website_kit` or a
		# subpackage such as `website_kit.pages`): the next `from . import x` would find it there and bind to the stand-in of an
		# earlier test.
		for name in imported:
			parent, _, child = name.rpartition(".")
			package = sys.modules.get(parent)
			if package is None or not name.startswith("website_kit."):
				continue
			if name in saved:
				setattr(package, child, saved[name])
			elif hasattr(package, child):
				delattr(package, child)
