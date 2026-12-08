"""The account link of the header leads to `/account`, which decides per request where each kind of visitor goes."""

from pathlib import Path

from website_kit import account, seo
from website_kit.pages import header

PKG = Path(__file__).resolve().parent.parent / "website_kit"


def test_each_kind_of_visitor_gets_its_own_place():
	assert account.target("Guest", None) == "/login?redirect-to=/account"
	assert account.target("Administrator", "System User") == "/app"
	assert account.target("a@example.com", "System User") == "/app"
	assert account.target("c@example.com", "Website User") == "/me"
	assert account.target("c@example.com", None) == "/me"


def test_a_guest_comes_back_to_the_same_rule_after_the_login():
	redirect = account.LOGIN.split("redirect-to=")[1]
	assert redirect == header.ACCOUNT_URL == "/account"


def test_the_header_link_is_the_route_that_decides():
	assert header.ACCOUNT_URL == "/account"
	assert (PKG / "www" / "account.html").is_file() and (PKG / "www" / "account.py").is_file()


def test_the_route_redirects_temporarily_and_is_never_cached():
	source = (PKG / "www" / "account.py").read_text(encoding="utf-8")
	assert "no_cache = 1" in source and "frappe.Redirect(302)" in source and "account.target(" in source


def test_the_route_is_a_service_route_for_crawlers():
	assert "/account" in seo.SERVICE_PATHS and "Disallow: /account\n" in seo.ROBOTS_OPEN


def test_the_open_robots_text_of_the_earlier_releases_is_still_the_kits_own():
	old = seo.ROBOTS_OPEN_BEFORE_0_3_9
	assert "/account" not in old and "Disallow: /me\n" in old
	assert seo.is_generated(old)
	assert seo.robots_change(old, True) == seo.ROBOTS_OPEN
