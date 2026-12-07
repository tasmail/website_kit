"""Release 0.3.8: the sample products can be added to the cart. A site that already has samples loaded gets the same stock display
that loading them now switches on (`shop.allow_adding_samples`): only while neither "Show stock availability" nor "Allow items not
in stock" is on, so a choice of the owner stays. A site without samples is left alone. The page cache is cleared once, because the
cached shop pages carry no button. Idempotent."""

from frappe.website.utils import clear_website_cache

from website_kit import shop


def execute():
	if shop.shop_installed() and shop.tagged("Item"):
		print(
			f"Website Kit: samples can be added to the cart: {shop.allow_adding_samples()}"
		)  # visible in the migrate log
	clear_website_cache()
