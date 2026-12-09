"""The language hook: a signed-in Website User keeps the language chosen with the kit's button (the `preferred_language` cookie)."""

import importlib
import sys
from types import SimpleNamespace

import pytest

USER_TYPES = {
	"Guest": "Website User",  # Frappe gives the Guest user the type Website User too
	"customer@example.com": "Website User",
	"staff@example.com": "System User",
	"Administrator": "System User",
}


@pytest.fixture
def hook(kit):
	"""`website_kit.language.before_request` against the stand-in `frappe`; `call(...)` returns the request language afterwards."""
	frappe = sys.modules["frappe"]
	frappe.session = SimpleNamespace(user="Guest")
	frappe.form_dict = {}
	frappe.get_cached_value = lambda doctype, name, field: (
		USER_TYPES.get(name) if (doctype, field) == ("User", "user_type") else None
	)
	module = importlib.import_module("website_kit.language")

	def call(user="customer@example.com", cookie="en", path="/quotations", method="GET", form=None, profile="uk"):
		frappe.session.user = user
		frappe.form_dict = form or {}
		cookies = {} if cookie is None else {"preferred_language": cookie}
		frappe.local.request = SimpleNamespace(method=method, path=path, cookies=cookies)
		frappe.local.lang = profile  # what Frappe set from the profile of a signed-in user
		module.before_request()
		return frappe.local.lang

	return call


@pytest.mark.parametrize("code", ["uk", "en"])
def test_a_website_user_gets_the_language_of_the_cookie_instead_of_the_profile(hook, code):
	assert hook(cookie=code, profile="uk" if code == "en" else "en") == code


def test_a_page_of_the_shop_and_the_portal_follows_the_cookie(hook):
	for path in ("/quotations/QTN-0001", "/cart", "/all-products", "/me", "/", "/en/about"):
		assert hook(path=path) == "en", path


def test_head_is_treated_like_get_as_frappe_serves_both_with_one_renderer(hook):
	assert hook(method="HEAD") == "en"


def test_a_guest_is_left_to_frappe(hook):
	assert hook(user="Guest") == "uk"


@pytest.mark.parametrize("user", ["staff@example.com", "Administrator"])
def test_a_user_of_the_desk_is_never_touched(hook, user):
	assert hook(user=user) == "uk"


def test_a_user_that_is_not_known_is_never_touched(hook):
	assert hook(user="stranger@example.com") == "uk"


def test_the_lang_parameter_of_the_request_stays_first(hook):
	assert hook(form={"_lang": "uk"}, profile="uk") == "uk"
	assert hook(form={"_lang": "en"}, cookie="uk", profile="en") == "en"
	assert hook(form={"_lang": ""}) == "uk"  # present, even if empty: Frappe decides


@pytest.mark.parametrize("cookie", [None, "", "de", "uk-UA", "UK", "ru", "en;", "../en"])
def test_a_cookie_that_is_not_a_language_of_the_kit_is_ignored(hook, cookie):
	assert hook(cookie=cookie) == "uk"


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "OPTIONS"])
def test_only_a_page_request_is_changed(hook, method):
	assert hook(method=method) == "uk"


@pytest.mark.parametrize(
	"path",
	[
		"/app",
		"/app/home",
		"/api/method/frappe.ping",
		"/assets/website_kit/css/wk.css",
		"/files/a.png",
		"/private/files/a.pdf",
		"/socket.io/",
		"/desk",
		"/desk/home",
	],
)
def test_the_desk_the_api_and_the_files_are_never_touched(hook, path):
	assert hook(path=path) == "uk"


def test_a_page_whose_name_only_starts_like_a_closed_prefix_is_a_website_page(hook):
	for path in ("/apple", "/application-form", "/files-and-more", "/api-docs"):
		assert hook(path=path) == "en", path


def test_outside_a_request_nothing_happens(hook):
	frappe = sys.modules["frappe"]
	frappe.session.user = "customer@example.com"
	frappe.local.lang = "uk"
	importlib.import_module("website_kit.language").before_request()
	assert frappe.local.lang == "uk"


def test_the_hook_is_registered_and_runs_after_the_other_hooks_of_the_kit(hook):
	from website_kit import hooks

	assert hooks.before_request[-1] == "website_kit.language.before_request"
	assert callable(importlib.import_module("website_kit.language").before_request)
	assert len(hooks.before_request) == len(set(hooks.before_request))
