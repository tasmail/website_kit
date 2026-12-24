"""The account link of the header leads to `/account`, which decides per request where each kind of visitor goes."""

import importlib.util
import sys
import types
from pathlib import Path

from website_kit import account, seo
from website_kit.pages import header

PKG = Path(__file__).resolve().parent.parent / "website_kit"


def test_each_kind_of_visitor_gets_its_own_place():
	assert account.target("Guest", None) == "/login?redirect-to=/account"
	assert account.target("Administrator", "System User") == "/app"
	assert account.target("a@example.com", "System User") == "/app"
	assert account.target("c@example.com", "Website User") == "/me"


def test_every_user_type_but_the_website_user_goes_to_the_desk():
	"""As `frappe/www/login.py`: only a Website User is a customer; any other type (also one this release does not know) works in the Desk."""
	for user_type in ("System User", "Desk User", "Newer Type", None):
		assert account.target("a@example.com", user_type) == "/app", user_type


def test_the_default_path_of_frappe_is_used_for_the_desk_and_never_for_the_portal():
	assert account.target("a@example.com", "System User", "/app/home") == "/app/home"
	assert account.target("a@example.com", "System User", "") == "/app"
	assert account.target("c@example.com", "Website User", "/app/home") == "/me"
	assert account.target("Guest", None, "/app/home") == account.LOGIN


def test_a_guest_comes_back_to_the_same_rule_after_the_login():
	redirect = account.LOGIN.split("redirect-to=")[1]
	assert redirect == header.ACCOUNT_URL == "/account"


def test_the_header_link_is_the_route_that_decides():
	assert header.ACCOUNT_URL == "/account"
	assert (PKG / "www" / "account.html").is_file() and (PKG / "www" / "account.py").is_file()


def load_route(monkeypatch, user, user_type, default_path="/app/home", form_dict=None):
	"""`www/account.py` loaded against a stand-in `frappe` for one signed-in (or guest) request."""

	class Redirect(Exception):
		def __init__(self, http_status_code=301):
			self.http_status_code = http_status_code

	apps = types.ModuleType("frappe.apps")
	if isinstance(default_path, Exception):

		def get_default_path():
			raise default_path
	else:

		def get_default_path():
			return default_path

	apps.get_default_path = get_default_path
	frappe = types.ModuleType("frappe")
	frappe.session = types.SimpleNamespace(user=user)
	frappe.form_dict = form_dict or {}
	frappe.get_cached_value = lambda doctype, name, field: user_type
	frappe.local = types.SimpleNamespace(flags=types.SimpleNamespace())
	frappe.Redirect = Redirect
	frappe.apps = apps
	monkeypatch.setitem(sys.modules, "frappe", frappe)
	monkeypatch.setitem(sys.modules, "frappe.apps", apps)
	spec = importlib.util.spec_from_file_location("account_route", PKG / "www" / "account.py")
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module, frappe


def where(monkeypatch, user, user_type, default_path="/app/home", form_dict=None):
	module, frappe = load_route(monkeypatch, user, user_type, default_path, form_dict)
	assert module.no_cache == 1  # the answer depends on who asks
	try:
		module.get_context({})
	except frappe.Redirect as raised:
		assert raised.http_status_code == 302  # temporary
		return frappe.local.flags.redirect_location
	raise AssertionError("the route did not redirect")


def test_the_route_sends_each_kind_of_user_on_with_a_temporary_redirect(monkeypatch):
	assert where(monkeypatch, "Guest", None) == "/login?redirect-to=/account"
	assert where(monkeypatch, "a@example.com", "System User") == "/app/home"
	assert (
		where(monkeypatch, "a@example.com", "Desk User", "/apps") == "/apps"
	)  # a type this release does not know: the Desk
	assert where(monkeypatch, "c@example.com", "Website User") == "/me"


def test_the_route_falls_back_to_the_desk_when_frappe_has_no_default_path(monkeypatch):
	assert where(monkeypatch, "a@example.com", "System User", None) == "/app"
	assert where(monkeypatch, "a@example.com", "System User", RuntimeError("no apps")) == "/app"


def test_the_route_is_a_service_route_for_crawlers():
	assert "Disallow: /account$\n" in seo.ROBOTS_OPEN
	assert "Disallow: /account\n" not in seo.ROBOTS_OPEN  # the prefix would also close /accounting


def test_the_open_robots_text_of_the_earlier_releases_is_still_the_kits_own():
	old = seo.ROBOTS_OPEN_BEFORE_0_3_9
	assert "/account" not in old and "Disallow: /me\n" in old
	assert seo.is_generated(old)
	assert seo.robots_change(old, True) == seo.ROBOTS_OPEN


def test_a_guest_keeps_the_language_of_the_request_on_the_way_to_the_login_form(monkeypatch):
	"""Frappe reads `_lang` for one request only, so the redirect carries it to the login form (a language the kit has pages in)."""
	assert account.target("Guest", None, lang="uk") == "/login?redirect-to=/account&_lang=uk"
	assert account.target("Guest", None, lang="en") == "/login?redirect-to=/account&_lang=en"
	for other in (None, "", "de", "uk&x=1", "../uk"):
		assert account.target("Guest", None, lang=other) == account.LOGIN
	assert account.target("c@example.com", "Website User", lang="uk") == "/me"  # a signed-in user: as before
	assert where(monkeypatch, "Guest", None, form_dict={"_lang": "uk"}) == "/login?redirect-to=/account&_lang=uk"
	assert where(monkeypatch, "Guest", None, form_dict={"_lang": "<x>"}) == account.LOGIN
