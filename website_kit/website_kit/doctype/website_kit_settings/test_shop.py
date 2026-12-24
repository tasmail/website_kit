"""Frappe integration tests of the shop actions; they need ERPNext, Webshop and a finished setup wizard (else they skip)."""

from unittest import mock

import frappe

try:  # Frappe 16
	from frappe.tests import IntegrationTestCase as TestCase
except ImportError:  # Frappe 15
	from frappe.tests.utils import FrappeTestCase as TestCase

from website_kit import api, runtime, samples, setup, shop

SETTINGS = "Website Kit Settings"
TEST_UNIT = "WK test unit"


class TestShop(TestCase):
	def setUp(self):
		if not (shop.shop_installed() and frappe.db.count("Company")):
			self.skipTest("ERPNext, Webshop and a company are needed")
		frappe.set_user("Administrator")
		shop.remove_samples()
		self.reset_webshop()
		frappe.defaults.clear_default(shop.MENU_MARKER)
		website_settings = frappe.get_doc("Website Settings")
		website_settings.set("top_bar_items", [r for r in website_settings.top_bar_items if r.url != "/all-products"])
		website_settings.save(ignore_permissions=True)

	def tearDown(self):
		if shop.shop_installed():
			shop.remove_samples()
		frappe.db.commit()

	def test_enable_shop_sets_company_price_list_and_menu_and_is_idempotent(self):
		first = shop.enable_shop()
		settings = frappe.get_doc("Webshop Settings")
		self.assertEqual(settings.enabled, 1)
		self.assertTrue(settings.company and settings.price_list and settings.default_customer_group)
		self.assertEqual((settings.show_price, settings.products_per_page), (1, 12))
		self.assertTrue(any(row.url == "/all-products" for row in frappe.get_doc("Website Settings").top_bar_items))
		self.assertIsInstance(first, dict)
		self.assertEqual(shop.enable_shop(), {})
		self.assertEqual(
			len([r for r in frappe.get_doc("Website Settings").top_bar_items if r.url == "/all-products"]), 1
		)

	def test_a_chosen_price_list_is_kept(self):
		shop.enable_shop()
		other = self.other_price_list()
		frappe.db.set_single_value("Webshop Settings", "price_list", other)
		frappe.clear_document_cache("Webshop Settings", "Webshop Settings")
		shop.enable_shop()
		self.assertEqual(frappe.get_doc("Webshop Settings").price_list, other)

	def other_price_list(self):
		currency = frappe.get_cached_value("Company", shop.default_company(), "default_currency")
		current = frappe.db.get_single_value("Webshop Settings", "price_list")
		name = "WK Other Price List"
		if not frappe.db.exists("Price List", name):
			frappe.get_doc(
				{"doctype": "Price List", "price_list_name": name, "currency": currency, "selling": 1, "enabled": 1}
			).insert(ignore_permissions=True)
		self.assertNotEqual(name, current)
		return name

	def reset_webshop(self, **values):
		frappe.db.set_single_value(
			"Webshop Settings",
			{
				"enabled": 0,
				"show_price": 0,
				"products_per_page": 6,
				"enable_field_filters": 0,
				"price_list": "",
				"show_stock_availability": 0,
				"allow_items_not_in_stock": 0,
				**values,
			},
		)
		frappe.clear_document_cache("Webshop Settings", "Webshop Settings")

	def test_customer_display_choices_are_kept(self):
		self.reset_webshop(products_per_page=24)  # the customer set a page size before the first enable
		shop.enable_shop()
		settings = frappe.get_doc("Webshop Settings")
		self.assertEqual((settings.enabled, settings.products_per_page, settings.show_price), (1, 24, 1))
		# a shop that already runs, with its own price list
		self.reset_webshop(
			enabled=1, show_price=0, products_per_page=9, enable_field_filters=0, price_list=self.other_price_list()
		)
		self.assertEqual(shop.enable_shop(), {})
		settings = frappe.get_doc("Webshop Settings")
		self.assertEqual((settings.show_price, settings.products_per_page, settings.enable_field_filters), (0, 9, 0))

	def test_loading_samples_does_not_switch_the_shop_on_or_change_its_settings(self):
		self.reset_webshop(products_per_page=24)
		shop.load_samples()
		settings = frappe.get_doc("Webshop Settings")
		self.assertEqual(
			(settings.enabled, settings.products_per_page, settings.show_price, settings.price_list), (0, 24, 0, "")
		)
		self.assertEqual(len(shop.tagged("Item Price")), len(samples.ITEMS))

	def test_a_sample_is_in_stock_for_webshop_after_loading_and_an_owners_option_is_kept(self):
		from webshop.webshop.shopping_cart.product_info import get_product_info_for_website

		code = samples.item_code("mug")
		self.reset_webshop(enabled=1)
		shop.load_samples()
		frappe.clear_document_cache("Webshop Settings", "Webshop Settings")
		self.assertEqual(frappe.db.get_single_value("Webshop Settings", "show_stock_availability"), 1)
		info = get_product_info_for_website(code, skip_quotation_creation=True).product_info
		self.assertTrue(info.get("in_stock"))  # the condition of Webshop's Add to Cart button
		self.reset_webshop(enabled=1, allow_items_not_in_stock=1)
		shop.load_samples()
		self.assertEqual(frappe.db.get_single_value("Webshop Settings", "show_stock_availability"), 0)

	def test_loading_samples_with_the_shop_on_and_no_price_list_uses_the_default_list(self):
		self.reset_webshop(enabled=1)
		self.assertEqual(shop.load_samples()["created"], len(samples.ITEMS))
		self.assertTrue(frappe.db.get_value("Item Price", {"item_code": samples.item_code("mug")}, "price_list"))

	def own_file(self, name, private=0, attach=None, content="<svg xmlns='http://www.w3.org/2000/svg'/>"):
		doc = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": name,
				"content": content,
				"is_private": private,
				"attached_to_doctype": attach[0] if attach else None,
				"attached_to_name": attach[1] if attach else None,
			}
		).insert(ignore_permissions=True)
		return doc.name

	def test_a_customers_own_files_named_like_samples_are_never_deleted(self):
		shop.load_samples()
		# the customer's own Item (not tagged) that carries files named like the kit's pictures
		own_item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "WK-OWN-FILES",
				"item_name": "Own",
				"item_group": shop.root_of("Item Group"),
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert(ignore_permissions=True)
		self.addCleanup(lambda: frappe.delete_doc("Item", own_item.name, force=True, ignore_permissions=True))
		own = {
			"unattached public svg": self.own_file("wk-sample-own.svg"),
			"unattached private svg": self.own_file("wk-sample-private.svg", private=1),
			"public text": self.own_file("wk-sample-price-list.txt", content="prices"),
			"public svg on the customer's item": self.own_file("wk-sample-item.svg", attach=("Item", own_item.name)),
			"private svg on the customer's item": self.own_file(
				"wk-sample-item-private.svg", private=1, attach=("Item", own_item.name)
			),
			"text on the customer's item": self.own_file(
				"wk-sample-notes.txt", attach=("Item", own_item.name), content="notes"
			),
		}
		mug = samples.item_code("mug")
		on_sample = self.own_file(
			"wk-sample-on-a-sample.txt", attach=("Item", mug), content="x"
		)  # a non-svg on a sample item
		private_on_sample = self.own_file("wk-sample-private-on-a-sample.svg", private=1, attach=("Item", mug))
		found = set(shop.sample_files())
		self.assertFalse(found & set(own.values()), "the selector picked a customer's file")
		self.assertNotIn(on_sample, found)
		self.assertNotIn(private_on_sample, found)
		self.assertEqual(
			len(found), 2 * len(samples.ITEMS), "the kit's own pictures are found (Item and Website Item records)"
		)
		shop.remove_samples()
		for label, name in own.items():
			self.assertTrue(frappe.db.exists("File", name), label)
			frappe.delete_doc("File", name, force=True, ignore_permissions=True)
		self.assertEqual(shop.leftovers()["files"], 0)

	def test_a_failed_load_removes_the_pictures_it_wrote(self):
		import os

		folder = frappe.get_site_path("public", "files")
		before = {f for f in os.listdir(folder) if f.startswith("wk-sample-")}
		original = frappe.get_doc
		calls = {"n": 0}

		def broken(*args, **kwargs):
			doc = original(*args, **kwargs)
			if args and isinstance(args[0], dict) and args[0].get("doctype") == "Website Item":
				calls["n"] += 1
				if calls["n"] == 3:
					raise RuntimeError("boom")
			return doc

		with mock.patch("frappe.get_doc", broken), self.assertRaises(RuntimeError):
			shop.load_samples()
		frappe.db.rollback()
		self.assertEqual({f for f in os.listdir(folder) if f.startswith("wk-sample-")}, before)
		self.assertEqual(sum(shop.leftovers()["tagged"].values()), 0)

	def test_samples_load_and_remove_cleanly(self):
		loaded = shop.load_samples()
		self.assertEqual(loaded["created"], len(samples.ITEMS))
		self.assertEqual(shop.load_samples()["created"], 0)  # idempotent
		for doctype in ("Item", "Website Item", "Item Price"):
			self.assertEqual(len(shop.tagged(doctype)), len(samples.ITEMS), doctype)
		self.assertTrue(frappe.db.exists("Item Group", samples.group_name(shop.site_language())))
		item = frappe.get_doc("Item", samples.item_code("mug"))
		self.assertEqual((item.is_stock_item, item.is_sales_item), (0, 1))
		website_item = frappe.get_doc("Website Item", {"item_code": item.name})
		self.assertEqual(website_item.published, 1)
		self.assertTrue(website_item.website_image.startswith("/files/wk-sample-"))
		# Webshop attaches a second File record to the Website Item for the same picture
		self.assertEqual(
			len({frappe.db.get_value("File", name, "file_url") for name in shop.sample_files()}), len(samples.ITEMS)
		)
		self.assertEqual(frappe.get_doc("File", shop.sample_files()[0]).is_private, 0)
		rate = frappe.db.get_value("Item Price", {"item_code": item.name}, "price_list_rate")
		self.assertEqual(rate, samples.ITEMS[0][5])
		result = shop.remove_samples()
		self.assertEqual(result["kept"], [])
		after = shop.leftovers()
		self.assertEqual(after["tagged"], {"Item": 0, "Item Group": 0, "Item Price": 0, "Website Item": 0, "UOM": 0})
		self.assertEqual(
			(after["files"], after["stock_ledger_entries"], after["bins"], after["gl_entries"]), (0, 0, 0, 0)
		)
		self.assertFalse(frappe.db.exists("Item", samples.item_code("mug")))

	def test_loading_samples_never_creates_stock_or_accounting_entries(self):
		before = (frappe.db.count("Stock Ledger Entry"), frappe.db.count("GL Entry"), frappe.db.count("Bin"))
		shop.load_samples()
		self.assertEqual(
			(frappe.db.count("Stock Ledger Entry"), frappe.db.count("GL Entry"), frappe.db.count("Bin")), before
		)

	def test_removal_leaves_a_customers_own_products_alone(self):
		shop.ensure_tag_fields()
		own = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "WK-OWN-ITEM",
				"item_name": "Own",
				"item_group": shop.root_of("Item Group"),
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert(ignore_permissions=True)
		self.addCleanup(lambda: frappe.delete_doc("Item", own.name, force=True, ignore_permissions=True))
		shop.load_samples()
		shop.remove_samples()
		self.assertTrue(frappe.db.exists("Item", "WK-OWN-ITEM"))

	def test_an_item_that_a_document_uses_is_kept_and_named(self):
		shop.load_samples()
		code = samples.item_code("mug")
		customer = frappe.db.get_value("Customer", {}, "name")
		if not customer:
			customer = (
				frappe.get_doc(
					{
						"doctype": "Customer",
						"customer_name": "WK test customer",
						"customer_group": shop.default_customer_group(),
						"territory": shop.root_of("Territory"),
					}
				)
				.insert(ignore_permissions=True)
				.name
			)
		order = frappe.get_doc(
			{
				"doctype": "Quotation",
				"quotation_to": "Customer",
				"party_name": customer,
				"order_type": "Shopping Cart",
				"items": [{"item_code": code, "qty": 1}],
			}
		).insert(ignore_permissions=True)
		result = shop.remove_samples()
		self.assertEqual(result["kept"], [code])
		self.assertTrue(frappe.db.exists("Item", code))
		self.assertTrue(shop.sample_files())  # the pictures stay while an item stays
		frappe.delete_doc("Quotation", order.name, force=True, ignore_permissions=True)
		self.assertEqual(shop.remove_samples()["kept"], [])
		self.assertEqual(sum(shop.leftovers()["tagged"].values()), 0)

	def menu_items(self):
		return [frappe._dict(label="Shop", url="/all-products"), frappe._dict(label="About", url="/about")]

	def test_the_shop_menu_entry_follows_the_published_products(self):
		shop.enable_shop()
		items = self.menu_items()
		self.assertFalse(shop.has_products())
		self.assertEqual([i.label for i in shop.visible_menu(items)], ["About"])
		context = runtime.update_website_context(frappe._dict(top_bar_items=items))
		self.assertEqual([i.label for i in context["top_bar_items"]], ["About"])
		shop.load_samples()
		self.assertTrue(shop.has_products())
		self.assertEqual([i.label for i in shop.visible_menu(items)], ["Shop", "About"])
		shop.remove_samples()
		self.assertFalse(shop.has_products())

	def test_deleting_the_last_published_item_from_the_desk_hides_the_entry(self):
		shop.enable_shop()
		shop.load_samples()
		names = frappe.get_all("Website Item", filters={"published": 1}, pluck="name")
		for name in names[:-1]:
			frappe.delete_doc("Website Item", name, ignore_permissions=True, force=True)
		self.assertTrue(shop.has_products())
		self.assertEqual(len(shop.visible_menu(self.menu_items())), 2)
		# `_functions`: Frappe 16 looks into the queue before it adds its own flush of the document cache
		with (
			mock.patch.object(shop, "clear_website_pages") as cleared,
			mock.patch.object(frappe.db, "after_commit", mock.Mock(add=lambda fn: fn(), _functions=[])),
		):
			frappe.delete_doc("Website Item", names[-1], ignore_permissions=True, force=True)
		cleared.assert_called_once()
		self.assertFalse(shop.has_products())
		self.assertEqual([i.label for i in shop.visible_menu(self.menu_items())], ["About"])

	def test_the_answer_is_never_cached_across_a_rollback(self):
		shop.enable_shop()
		frappe.db.savepoint("wk_menu")
		shop.load_samples()
		self.assertTrue(shop.has_products())
		frappe.db.rollback(save_point="wk_menu")
		self.assertFalse(shop.has_products())  # a cold or warm cache gives the same answer: there is none

	def test_a_rolled_back_change_never_flushes_the_page_cache(self):
		"""The flush is queued for the commit; a full rollback drops the queue, so a failed request flushes nothing."""
		shop.enable_shop()
		frappe.db.commit()  # nothing of the setup may be left in the queue
		with mock.patch.object(shop, "clear_website_pages") as flushed:
			shop.load_samples()  # publishes the first Website Item: the answer flips, a flush is queued
			frappe.db.rollback()
			frappe.db.commit()
			flushed.assert_not_called()
			self.assertFalse(shop.has_products())
			shop.load_samples()
			frappe.db.commit()
			flushed.assert_called()  # the same change, committed, does flush

	def test_a_page_cache_flush_is_queued_only_when_the_answer_flips(self):
		shop.enable_shop()
		shop.load_samples()
		queued = []
		with mock.patch.object(frappe.db, "after_commit", mock.Mock(add=queued.append, _functions=queued)):
			item = frappe.get_doc("Website Item", {"item_code": samples.item_code("mug")})
			item.short_description = "changed"
			item.save(ignore_permissions=True)  # many published items: no flip
		self.assertNotIn(shop.clear_website_pages, queued)

	def test_the_menu_entry_needs_the_shop_to_be_on_and_is_not_added_again_after_the_customer_removed_it(self):
		shop.load_samples()
		self.reset_webshop(enabled=0)
		self.assertEqual(len(shop.visible_menu(self.menu_items())), 1)  # products exist but the shop is off
		self.reset_webshop(enabled=1)
		self.assertEqual(len(shop.visible_menu(self.menu_items())), 2)
		frappe.defaults.clear_default(shop.MENU_MARKER)
		shop.add_menu_entry()
		website_settings = frappe.get_doc("Website Settings")
		website_settings.set("top_bar_items", [r for r in website_settings.top_bar_items if r.url != "/all-products"])
		website_settings.save(ignore_permissions=True)
		self.assertEqual(shop.add_menu_entry(), {})
		self.assertFalse(any(r.url == "/all-products" for r in frappe.get_doc("Website Settings").top_bar_items))

	def test_the_context_links_the_shop_css_and_body_class_only_on_shop_pages_while_the_shop_is_on(self):
		self.reset_webshop(enabled=0)
		self.assertNotIn(
			"wk-shop.css", runtime.update_website_context(frappe._dict(route="all-products"))["head_include"]
		)
		shop.enable_shop()
		frappe.clear_document_cache("Webshop Settings", "Webshop Settings")
		values = runtime.update_website_context(frappe._dict(route="all-products", body_class="x"))
		self.assertIn("wk-shop.css", values["head_include"])
		self.assertEqual(values["body_class"], "x wk-shop")
		for context in (frappe._dict(route="about"), frappe._dict(route="")):
			other = runtime.update_website_context(context)
			self.assertNotIn("wk-shop.css", other["head_include"])
			self.assertNotIn("body_class", other)
		self.assertIn("wk-shop.css", runtime.update_website_context(frappe._dict(route="cart"))["head_include"])
		self.assertIn(
			"wk-shop.css",
			runtime.update_website_context(frappe._dict(route="x", doctype="Website Item"))["head_include"],
		)

	def test_samples_are_made_in_the_language_of_the_site_not_of_the_user(self):
		original = frappe.db.get_single_value("System Settings", "language")
		self.addCleanup(lambda: frappe.db.set_single_value("System Settings", "language", original))
		mug = samples.ITEMS[0]
		for language in ("uk", "en"):
			shop.remove_samples()
			frappe.db.set_single_value("System Settings", "language", language)
			frappe.local.lang = "de"  # the person pressing the button may use any language
			try:
				shop.load_samples()
			finally:
				frappe.local.lang = "en"
			self.assertEqual(shop.site_language(), language)
			name = frappe.db.get_value("Item", samples.item_code(mug[0]), "item_name")
			self.assertEqual(name, mug[6][language][0])
			self.assertEqual(
				frappe.db.get_value("Website Item", {"item_code": samples.item_code(mug[0])}, "web_item_name"), name
			)
			code = samples.item_code(mug[0])
			self.assertEqual(
				frappe.db.get_value("Item", code, "stock_uom"), "Nos", "the stock unit, whatever the language"
			)
			self.assertEqual(frappe.db.get_value("Item", code, "item_group"), samples.group_name(language))

	@mock.patch.object(
		samples, "UOM", TEST_UNIT
	)  # the stock unit "Nos" exists on every site; a unit of its own shows the tagging
	def test_the_unit_and_group_the_kit_made_go_with_the_samples_and_ones_that_existed_stay(self):
		original = frappe.db.get_single_value("System Settings", "language")
		self.addCleanup(lambda: frappe.db.set_single_value("System Settings", "language", original))
		frappe.db.set_single_value("System Settings", "language", "uk")
		if frappe.db.exists("UOM", TEST_UNIT):
			self.skipTest("the site already has the unit, nothing to check")
		shop.load_samples()
		self.assertTrue(frappe.db.exists("UOM", TEST_UNIT) and frappe.db.exists("Item Group", "Зразки"))
		self.assertEqual(shop.tagged("UOM"), [TEST_UNIT])
		shop.remove_samples()
		self.assertFalse(frappe.db.exists("UOM", TEST_UNIT) or frappe.db.exists("Item Group", "Зразки"))
		# a unit that exists before the load is used as it is, never tagged, and survives the removal
		frappe.get_doc({"doctype": "UOM", "uom_name": TEST_UNIT, "enabled": 1}).insert(ignore_permissions=True)
		shop.load_samples()
		self.assertEqual(shop.tagged("UOM"), [])
		shop.remove_samples()
		self.assertTrue(frappe.db.exists("UOM", TEST_UNIT))
		frappe.delete_doc("UOM", TEST_UNIT, ignore_permissions=True, force=True)

	@mock.patch.object(samples, "UOM", TEST_UNIT)
	def test_a_unit_or_group_that_a_customer_document_uses_is_kept_and_named(self):
		original = frappe.db.get_single_value("System Settings", "language")
		self.addCleanup(lambda: frappe.db.set_single_value("System Settings", "language", original))
		frappe.db.set_single_value("System Settings", "language", "uk")
		if frappe.db.exists("UOM", TEST_UNIT) or frappe.db.exists("Item Group", "Зразки"):
			self.skipTest("the site already has the unit or the group")
		shop.load_samples()
		self.assertEqual(shop.tagged("UOM"), [TEST_UNIT])
		# a link that the old check (Item.stock_uom only) did not see: a conversion factor of the customer's
		category = frappe.db.get_value("UOM Category", {}, "name")
		if not category:
			category = (
				frappe.get_doc({"doctype": "UOM Category", "category_name": "WK test"})
				.insert(ignore_permissions=True)
				.name
			)
		factor = frappe.get_doc(
			{
				"doctype": "UOM Conversion Factor",
				"category": category,
				"from_uom": TEST_UNIT,
				"to_uom": "Nos",
				"value": 1,
			}
		).insert(ignore_permissions=True)
		self.addCleanup(
			lambda: frappe.delete_doc("UOM Conversion Factor", factor.name, force=True, ignore_permissions=True)
		)
		result = shop.remove_samples()
		self.assertTrue(frappe.db.exists("UOM", TEST_UNIT), "a unit that a document links to was deleted")
		self.assertIn(f"UOM: {TEST_UNIT}", result["kept"])
		self.assertEqual(result["removed"]["Item"], len(samples.ITEMS))
		frappe.delete_doc("UOM Conversion Factor", factor.name, force=True, ignore_permissions=True)
		result = shop.remove_samples()
		self.assertFalse(frappe.db.exists("UOM", TEST_UNIT))
		self.assertEqual(result["kept"], [])

	def test_the_product_page_shows_the_unit_of_a_sample_in_ukrainian_and_the_desk_keeps_the_translation_of_erpnext(
		self,
	):
		from frappe.translate import get_translations_from_apps
		from webshop.webshop.shopping_cart.product_info import get_product_info_for_website

		self.reset_webshop(enabled=1)
		shop.load_samples()
		frappe.clear_document_cache("Webshop Settings", "Webshop Settings")
		self.assertEqual(frappe.db.get_value("Item", samples.item_code("mug"), "stock_uom"), "Nos")
		original = frappe.local.lang
		self.addCleanup(setattr, frappe.local, "lang", original)
		frappe.local.lang = "uk"
		context = frappe._dict(
			route="mug", doctype="Website Item", **{samples.TAG_FIELD: 1},
			shopping_cart=get_product_info_for_website(samples.item_code("mug"), skip_quotation_creation=True),
		)  # fmt: skip
		self.assertEqual(context.shopping_cart["product_info"]["uom"], "Nos")
		runtime.update_website_context(context)
		self.assertEqual(context.shopping_cart["product_info"]["uom"], "шт")
		# the row has a context: the apps' own translation of the plain word is not replaced (ERPNext says "Пп" for "Nos")
		others = [app for app in frappe.get_installed_apps() if app != "website_kit"]
		self.assertEqual(frappe._("Nos"), get_translations_from_apps("uk", others).get("Nos", "Nos"))
		self.assertEqual(frappe._("Nos", context="Shop unit"), "шт")
		frappe.local.lang = "en"
		context.shopping_cart["product_info"]["uom"] = "Nos"
		runtime.update_website_context(context)
		self.assertEqual(context.shopping_cart["product_info"]["uom"], "Nos")

	def test_the_navbar_values_carry_the_links_the_guard_and_on_shop_pages_the_strings(self):
		shop.enable_shop()
		frappe.clear_document_cache("Webshop Settings", "Webshop Settings")
		other = runtime.update_website_context(frappe._dict(route="login"))[
			"wk"
		]  # Frappe's login page replaces head_include
		self.assertIn("wk.css", other["links"])
		self.assertNotIn("wk-shop.css", other["links"])
		self.assertIn("file_uploader.bundle.js", other["scripts"])
		self.assertNotIn("f._messages", other["scripts"])
		frappe.local.lang = "uk"
		try:
			values = runtime.update_website_context(frappe._dict(route="all-products"))["wk"]
		finally:
			frappe.local.lang = "en"
		# head_include carries the sheets of an ordinary page, so the navbar adds none (they would be linked twice)
		self.assertEqual(values["links"], "")
		self.assertIn("wk-shop.css", runtime.update_website_context(frappe._dict(route="all-products"))["head_include"])
		self.assertIn("f._messages", values["scripts"])
		self.assertIn("Додати в кошик", values["scripts"])
		self.assertNotIn("{{", values["links"] + values["scripts"])

	def test_the_header_function_gives_every_page_the_same_menu(self):
		from website_kit import jinja_api

		shop.enable_shop()
		shop.load_samples()
		html = jinja_api.wk_header("")
		self.assertIn("wk-header__burger", html)
		self.assertEqual(html.count('href="/all-products"'), 2)  # the wide menu and the one in the disclosure
		self.assertEqual(jinja_api.wk_header("uk"), jinja_api.wk_header("uk"))
		self.assertNotIn('href="/account"', jinja_api.wk_header("uk", "x"))

	def test_status_and_methods(self):
		self.assertEqual(api.shop_status()["samples"], 0)
		api.load_samples()
		self.assertEqual(api.shop_status()["samples"], len(samples.ITEMS))
		self.assertEqual(api.shop_status()["published"], len(samples.ITEMS))
		api.remove_samples()
		for name in ("enable_shop", "load_samples", "remove_samples", "personalize"):
			methods = frappe.allowed_http_methods_for_whitelisted_func[getattr(api, name)]
			self.assertEqual(list(methods), ["POST"], name)  # a list in Frappe 15, a tuple in Frappe 16
		for name in ("shop_status", "enable_shop", "load_samples", "remove_samples", "personalize"):
			self.assertIn(getattr(api, name), frappe.whitelisted)
			self.assertNotIn(getattr(api, name), frappe.guest_methods)


class TestSetupStage(TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.brand = frappe.db.get_single_value(SETTINGS, "brand_name")
		self.contact = {
			f: frappe.db.get_single_value("Contact Us Settings", f) for f in ("email_id", "phone", "address_title")
		}
		frappe.db.set_single_value(SETTINGS, "brand_name", "")
		for field in self.contact:
			frappe.db.set_single_value("Contact Us Settings", field, "")

	def tearDown(self):
		settings = frappe.get_doc(SETTINGS)
		settings.brand_name = self.brand or ""
		settings.save(ignore_permissions=True)
		for field, value in self.contact.items():
			frappe.db.set_single_value("Contact Us Settings", field, value or "")
		frappe.db.commit()

	def test_the_stage_fills_empty_values_once(self):
		args = {"company_name": "Ромашка ТОВ", "email": "admin-login@example.com", "phone": "+380441234567"}
		first = setup.from_wizard(args)
		self.assertEqual(first["brand_name"], "Ромашка ТОВ")
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "brand_name"), "Ромашка ТОВ")
		# the administrator's login address and any phone of the wizard never reach the public contact page
		self.assertFalse(frappe.db.get_single_value("Contact Us Settings", "email_id"))
		self.assertFalse(frappe.db.get_single_value("Contact Us Settings", "phone"))
		self.assertEqual(setup.from_wizard(args), {})  # idempotent
		self.assertEqual(setup.from_wizard({"company_name": "Other"}), {})  # nothing is overwritten
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "brand_name"), "Ромашка ТОВ")

	def test_a_failing_stage_is_logged_and_never_raises(self):
		with mock.patch.object(setup, "fill", side_effect=RuntimeError("boom")):
			self.assertEqual(setup.from_wizard({"company_name": "A"}), {})
		self.assertTrue(frappe.db.exists("Error Log", {"error": ["like", "%boom%"]}))

	def test_fill_clears_the_website_cache_when_it_writes(self):
		with mock.patch("frappe.website.utils.clear_website_cache") as cleared:
			setup.fill("Brand", "info@example.com")
			cleared.assert_called()
			cleared.reset_mock()
			setup.fill("Brand", "info@example.com")
			cleared.assert_not_called()
		self.assertEqual(frappe.db.get_single_value("Contact Us Settings", "email_id"), "info@example.com")

	def test_the_hook_returns_a_stage_with_one_task(self):
		self.assertIn("website_kit.setup.stages", frappe.get_hooks("setup_wizard_stages"))
		stages = setup.stages({"company_name": "A"})
		self.assertEqual(len(stages), 1)
		self.assertIs(stages[0]["tasks"][0]["fn"], setup.from_wizard)
		self.assertEqual(setup.from_wizard(None), {})

	def test_personalize_is_the_same_logic_and_applies_the_theme(self):
		result = setup.personalize()
		self.assertIsInstance(result, dict)
		self.assertEqual(setup.personalize(), {})
