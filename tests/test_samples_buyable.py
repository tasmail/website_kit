"""The sample products must get Webshop's "Add to Cart" button.

`webshop_product_page_button` and `webshop_catalogue_button` below copy the conditions of the Webshop release the kit runs against
(`product_info.py` and `item_add_to_cart.html` for the product page, `product_data_engine/query.py` and `product_ui/grid.js` for the
catalogue card), and `shop._create_samples` is run against a stand-in database so that the item fields come from the code the kit
really ships.
"""

import importlib
import sys
import types
from pathlib import Path
from types import SimpleNamespace

SETTINGS = "Webshop Settings"
DEFAULTS = {"enabled": 1, "show_stock_availability": 0, "allow_items_not_in_stock": 0}


class Doc(SimpleNamespace):
	def __init__(self, values):
		super().__init__(**values)
		self.values = values

	def insert(self, **kwargs):
		self.name = self.values.get("item_code") or self.values.get("file_name") or "x"
		self.file_url = "/files/" + self.name
		return self

	def get_full_path(self):
		return "/tmp/" + self.name


class Database:
	def __init__(self, **settings):
		self.single = {**DEFAULTS, **settings}
		self.writes = []

	def exists(self, doctype, name=None):
		return doctype != "Item"  # the group and the unit exist, the items do not

	def get_single_value(self, doctype, field):
		if (doctype, field) == ("System Settings", "language"):
			return "en"
		assert doctype == SETTINGS
		return self.single[field]

	def set_single_value(self, doctype, field, value):
		assert doctype == SETTINGS
		self.writes.append((field, value))
		self.single[field] = value


def make_shop(kit, **settings):
	"""`website_kit.shop` against a stand-in `frappe`."""
	frappe = sys.modules["frappe"]  # the stand-in of the `kit` fixture; the fixture puts everything back after the test
	shop = importlib.import_module("website_kit.shop")
	frappe.db = Database(**settings)
	frappe.get_doc = Doc
	frappe.clear_document_cache = lambda *args: None
	return shop, frappe.db


def create_samples(shop):
	"""The Item documents that `_create_samples` builds, as `frappe.get_doc` receives them."""
	made = []
	frappe = sys.modules["frappe"]
	frappe.get_doc = lambda values: made.append(values) or Doc(values)
	assert shop._create_samples("Standard Selling", []) == 10
	return [values for values in made if values["doctype"] == "Item"]


def webshop_product_page_button(settings, item, price=True, bin_qty=0, warehouse=None):
	"""`get_product_info_for_website` + `item_add_to_cart.html`: is the Add to Cart button in the page."""
	in_stock = None
	if settings["show_stock_availability"]:  # product_info.py: the stock status exists only then
		stock = bin_qty > 0 if warehouse else False  # get_web_item_qty_in_stock
		non_stock_status = 1  # get_non_stock_item_status: no product bundle
		in_stock = int(stock) if item["is_stock_item"] else non_stock_status
	return bool(price and (settings["allow_items_not_in_stock"] or in_stock))


def webshop_catalogue_button(settings, item, bin_qty=0, warehouse=None):
	"""`ProductQuery.get_stock_availability` + `grid.js get_primary_button`: is the Add to Cart button on the card."""
	in_stock = None  # the card carries no `in_stock` unless the stock display is on
	if settings["show_stock_availability"]:
		if not item["is_stock_item"]:
			in_stock = True  # no warehouse on the Website Item (a product bundle is the only other case)
		else:
			in_stock = bool(warehouse and bin_qty > 0)
	return bool(settings["enabled"] and (settings["allow_items_not_in_stock"] or in_stock))


def can_buy(settings, item, **stock):
	return webshop_product_page_button(settings, item, **stock) and webshop_catalogue_button(settings, item, **stock)


STOCK_ITEM = {"is_stock_item": 1}


def test_the_samples_are_non_stock_items_without_a_warehouse(kit):
	shop, _ = make_shop(kit)
	items = create_samples(shop)
	assert len(items) == 10 and {item["is_stock_item"] for item in items} == {0}


def test_the_fake_shows_the_fault_on_untouched_settings(kit):
	"""Webshop defaults: no sample has the button, and neither does a stock item that is in stock."""
	shop, db = make_shop(kit)
	for item in create_samples(shop):
		assert not webshop_product_page_button(db.single, item) and not webshop_catalogue_button(db.single, item)
	assert not can_buy(db.single, STOCK_ITEM, bin_qty=5, warehouse="Stores")


def test_loading_samples_turns_the_stock_display_on_and_every_sample_can_be_bought(kit):
	shop, db = make_shop(kit)
	items = create_samples(shop)
	assert shop.allow_adding_samples() is True
	assert db.writes == [("show_stock_availability", 1)]
	assert all(can_buy(db.single, item) for item in items)


def test_real_stock_items_keep_the_stock_rule(kit):
	shop, db = make_shop(kit)
	shop.allow_adding_samples()
	assert can_buy(db.single, STOCK_ITEM, bin_qty=5, warehouse="Stores")
	assert not can_buy(db.single, STOCK_ITEM, bin_qty=0, warehouse="Stores")  # none left
	assert not can_buy(db.single, STOCK_ITEM, bin_qty=5)  # no warehouse on the product


def test_a_choice_of_the_owner_is_kept(kit):
	for settings in (
		{"allow_items_not_in_stock": 1},
		{"show_stock_availability": 1},
		{"allow_items_not_in_stock": 1, "show_stock_availability": 1},
	):
		shop, db = make_shop(kit, **settings)
		assert shop.allow_adding_samples() is False
		assert db.writes == []
		assert {name: db.single[name] for name in settings} == settings


def test_it_is_idempotent_and_never_switches_the_shop_on(kit):
	shop, db = make_shop(kit, enabled=0)
	assert shop.allow_adding_samples() is True and shop.allow_adding_samples() is False
	assert db.writes == [("show_stock_availability", 1)] and db.single["enabled"] == 0


def test_load_samples_calls_it(kit):
	shop, db = make_shop(kit)
	sys.modules["frappe"].get_cached_value = lambda *args: "EUR"
	shop.shop_installed = lambda: True
	shop.tag_fields_exist = lambda: True
	shop.default_company = lambda: "Co"
	shop.default_price_list = lambda currency: "Standard Selling"
	shop._create_samples = lambda price_list, written: 10
	shop.tagged = lambda doctype: ["WK-SAMPLE-MUG"]
	shop.clear_cache = lambda: None
	db.single.update(company="Co", price_list="Standard Selling")
	assert shop.load_samples() == {"created": 10, "samples": 1}
	assert db.single["show_stock_availability"] == 1
	assert [write[0] for write in db.writes] == [
		"show_stock_availability"
	]  # nothing else of Webshop Settings is written


def run_patch(kit, samples, **settings):
	shop, db = make_shop(kit, **settings)
	cleared = []
	utils = types.ModuleType("frappe.website.utils")
	utils.clear_website_cache = lambda: cleared.append(1)
	website = types.ModuleType("frappe.website")
	website.utils = utils
	sys.modules["frappe.website"], sys.modules["frappe.website.utils"] = website, utils
	sys.modules["frappe"].website = website
	shop.shop_installed = lambda: True
	shop.tagged = lambda doctype: ["WK-SAMPLE-MUG"] if samples else []
	patch = importlib.import_module("website_kit.patches.v0_3.samples_buyable_0_3_8")
	patch.execute()
	patch.execute()  # idempotent
	return db, cleared


def test_the_patch_fixes_a_site_that_has_samples(kit):
	db, cleared = run_patch(kit, samples=True)
	assert db.writes == [("show_stock_availability", 1)] and cleared == [1, 1]


def test_the_patch_leaves_a_site_without_samples_and_a_chosen_option_alone(kit):
	db, cleared = run_patch(kit, samples=False)
	assert db.writes == [] and cleared == [1, 1]
	db, _ = run_patch(kit, samples=True, allow_items_not_in_stock=1)
	assert db.writes == []


def test_the_samples_use_the_tree_root_of_the_site_whatever_its_language(kit, monkeypatch):
	"""ERPNext names the roots of its trees in the language of the setup: on a site set up in Ukrainian the root Item Group is
	"Усі групи номенклатури", and a sample group under "All Item Groups" failed the link check. The root is looked up."""
	nestedset = types.ModuleType("frappe.utils.nestedset")
	nestedset.get_root_of = {"Item Group": "Усі групи номенклатури", "Customer Group": "Усі групи клієнтів"}.get
	monkeypatch.setitem(sys.modules, "frappe.utils.nestedset", nestedset)
	shop, db = make_shop(kit)
	db.exists = lambda doctype, name=None: False  # nothing of the samples exists yet
	db.get_value = lambda *args, **kwargs: None
	made = []
	sys.modules["frappe"].get_doc = lambda values: made.append(values) or Doc(values)
	shop._create_samples("Standard Selling", [])
	assert [values["parent_item_group"] for values in made if values["doctype"] == "Item Group"] == [
		"Усі групи номенклатури"
	]
	assert "All Item Groups" not in Path(shop.__file__).read_text(encoding="utf-8")


def test_the_default_customer_group_is_always_a_leaf(kit):
	"""ERPNext refuses a customer in a group of groups, so the shop's customer group is "Individual" or another leaf group (on a site
	set up in Ukrainian "Individual" does not exist), never the root of the tree."""
	shop, db = make_shop(kit)
	asked = []

	def get_value(doctype, filters, field, **kwargs):
		asked.append(filters)
		return "Фізична особа"

	db.get_value = get_value
	db.exists = lambda doctype, filters=None: False
	assert shop.default_customer_group() == "Фізична особа"
	assert asked == [{"is_group": 0}]
	db.exists = lambda doctype, filters=None: filters == {"name": "Individual", "is_group": 0}
	assert shop.default_customer_group() == "Individual"
