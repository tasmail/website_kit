# Changelog

## 0.3.16

- The kit's Ukrainian translations only fill gaps: a translation applies to the whole site, so the kit no longer replaces the
  standard Frappe or ERPNext wording. "Item Code" and "Qty" on the shop pages now read "Код номенклатури" and "Кількість" (ERPNext's
  words) instead of "Код товару" and "К-сть"; 35 rows that repeated the standard value are removed. The snapshot of the standard
  translations the tests compare with is taken from Frappe and ERPNext 16.

## 0.3.15

- Frappe 16: the heading of the shopping cart and of the booking page has the same space under the header as on Frappe 15 again.
  Frappe 16 dropped the top margin of the page content, so on a page without a breadcrumb the heading sat 16 px closer to the
  header. Pages with a breadcrumb, the login, password and "page not found" pages and Frappe 15 sites do not change.

## 0.3.14

- Frappe 16: the login page (also its sign-up and password-reminder forms), the page that sets a new password and the stock "page not
  found" page show the site's header and footer again, in the site's look. Frappe 16 renders these pages of its own without them (the
  login page shows the header only with Frappe's language picker), and the site's stylesheets reach the login page through the header,
  so the page also lost the site's fonts and colours and the footer showed as a bulleted list. Frappe 15 sites do not change. The
  "access denied" page keeps its full-page look, as on Frappe 15. Their text, fields and buttons follow the site's colours, so the
  heading of the login page is readable under a dark preset too.
- Frappe 16: the selected list toggle of the catalogue shows its icon, and the bag icon of the "Add to Cart" button of a product page
  shows; both were drawn in the colour of the button.
- The "Add to Cart" button of a product page is never narrower than its label on a wider screen: a longer label ("Додати до
  пропозиції" of a site that takes quotations) was cut off at its end. A label that fits keeps the width it had.
- Sample products load on a site set up in Ukrainian: the sample group was put under the English "All Item Groups", which such a
  site names "Усі групи номенклатури", so loading failed. The top group of the site is used, whatever its name. The customer group
  the shop falls back to when "Individual" does not exist is another group that holds no groups, never the top group, because
  ERPNext does not take a customer into a group of groups.
- A guest who opens the account link with a language in the address (`?_lang=uk`) gets the login form in that language.

## 0.3.13

- The rental box of a product page fits a phone screen. On screens narrower than 576 px the product details take the whole card
  (Webshop left them at 90 percent, so the rental box and the price tiles ended about 32 px short of the card's edge with an uneven
  right padding), the date and the time fields stack, so the date field no longer shows only "О...", and the price tiles are
  one row each, so "ЗА 1 ТИЖДЕНЬ" stays on one line. Wider screens do not change.
- The "Add to Cart" button of a product page is no longer cut to its first words on a phone: below 576 px it has the width of its label.
  The price in brackets moves to the next line as a whole instead of breaking inside the brackets.
- The shopping cart on a phone: the notes field shows its whole placeholder at 375 px (it showed only the first word), and the total
  "Усього ₴ 150.00" stays on one line.
- The title of the login page (the browser tab) is translated: a Ukrainian page showed the English "Login" while the other pages
  were translated. When Website Settings has a title prefix, the title is "prefix - Login" and stays as it is.

## 0.3.12

- The product list (the list view of All Products) no longer scrolls sideways on a phone for a signed-in customer. The buttons "Add to
  Cart" and "Go to Cart" were squeezed beside the product name and stuck out of the screen (the page was 447 px wide at 375 px in
  Ukrainian, 421 px in English). On screens narrower than 769 px the buttons get a line of their own under the name, at the end of the
  row, and stay visible. Wider screens and the grid view do not change.

## 0.3.11

- A signed-in customer keeps the language of the site pages they last opened. Before, the language held only on the page opened with
  the language button; every link after it (the page of a quotation after a request, the cart, the account pages) showed the language
  of the customer's profile again. Now the site's pages remember the language of the last ready-made page the customer visited (the
  language button changes it too), and the customer's own pages follow it: a customer whose profile language is English who opens the
  Ukrainian home page sees Ukrainian in the shop and the account pages until they open an English page. While this remembered
  language exists it is used instead of the profile language on the site's pages, also after signing out and in as another customer in
  the same browser. A customer with nothing remembered keeps the language of their profile. Users of the Desk, guests and the Desk
  pages are not affected.

## 0.3.10

- The shopping cart no longer scrolls sideways on a phone. On screens narrower than 576 px the cart's panels use a smaller padding, the
  product picture is 56 px instead of 100 px, and the product row and the notes field wrap and shrink, so the cart fits 360 to 414 px
  screens, and a 320 px screen no longer scrolls sideways either (the item table still reaches about 15 px past the panel's border there).
- The sample products always use the unit "Nos" (the stock unit of ERPNext), whatever the site language, and a Ukrainian visitor sees it as
  "шт" on the product page. Before, a Ukrainian site showed "Nos" there, or a second unit "шт" when the samples were loaded in Ukrainian.
  Sample products already on a site keep their unit; nothing is renamed or migrated, and "Nos" stays "Пп" in the Desk.

## 0.3.9

- New setting "Public website" in the website settings of the kit, on by default. On: the home page of the site is the ready-made
  company page, as before. Off: the main address no longer shows it and shows the sign-in page, or the home page you chose yourself;
  the ready-made Home, About, Contact and Privacy pages stay published at their own addresses and stay in the menu and the footer, and
  the header and footer of the shop and the other pages do not change. The change shows at
  once, without a restart. A home page you chose yourself is never replaced or cleared. A site that already has the kit keeps the
  setting on, so nothing changes for it. A new site installs with it on and stays closed to search engines.
- The "My account" link of the header no longer drops a user who works in the Desk into the customer portal. It leads to a new address, `/account`, which sends a visitor who is not signed in to the sign-in form and back, a user of the Desk to the Desk (to the start page the site has set for them), and a customer to their account page (`/me`). It works with the "Public website" switch on and off, and the address is closed to search engines. A site that had opened itself to search engines gets the address added to its robots rules when it is updated, unless you wrote those rules yourself.

## 0.3.8

- The sample products can be bought: a visitor sees the "Add to Cart" button (or "Add to Quote" while checkout is off) on a sample
  product page and on its card in the catalogue. Before, the shop showed no button on them. Loading the sample products now turns on
  "Show stock availability" in the shop settings when neither that option nor "Allow items not in stock" is on yet; the sample
  products then show "In stock". A site that chose either option keeps its choice. Sample products already on a site get the same
  setting when the site is updated. A product that is kept in stock is still offered only while
  it is in stock in the shop's warehouse; the shop now shows the stock status on all products.

## 0.3.7

- The footer is the same on every page of the site. The shop, product, cart, quotations, login and booking pages used to show a footer
  with only the copyright line; they now show the footer of the home page: the four links, your contact details and the copyright
  line. The footer links added in Website Settings stay and follow the four links on those pages. The copyright text and the
  address of Website Settings stay as well: the copyright text replaces the brand name in the last line, and the address is shown
  under it.
- Form fields on the shop pages (the date field, drop-down lists, text fields and the search box) have a visible border and a focus
  ring in the site's accent colour, and the drop-down lists show their arrow. Before, the fields had the colour of the page and
  could not be seen.

## 0.3.6

- The kit no longer adds a menu entry for the booking app and no longer offers it a brand colour: the booking app shows its pages
  with the site's own header, footer and theme and adds its menu entry as a Website Settings Top Bar Item. The partner entry of an app
  is used only for the sitemap and `llms.txt` (below). Install together with the booking app release that adds this Top Bar Item;
  with an older booking app the menu has no booking entry and its pages, mails and prints use its own default colour unless a brand
  colour is set in its settings.
- The "Online booking" page of 0.3.5 (`/online-booking`, `/en/online-booking`) is removed. An unedited page is deleted on update; a
  page the owner edited is kept but unpublished and is named in the note of the Website Kit Settings screen.
- The contact facts (also in the footer), the contact form and the reCAPTCHA paragraph carry classes of the kit stylesheet instead of
  inline styles. They look the same, and they keep their look on a page whose security policy forbids inline styles.
- A site that has the Online Booking app (foss_booking) now lists its booking page for search engines: the page is added to
  `sitemap.xml` and to a new `llms.txt` (a short text index of the site). Both appear only while the owner has opened the site to
  search engines, online booking is on and its page is meant for indexing, and the site's robots rules allow the address. Otherwise
  the sitemap is exactly the stock one and `llms.txt` answers "not found", as on a site without the booking app.

## 0.3.5

- A site that has the Online Booking app (foss_booking) gets one more page, "Online booking" (`/online-booking`, `/en/online-booking`),
  made of the standard header and footer and the booking frame. The page is created while the booking app is installed; while online
  booking is switched off, and after the booking app is removed, the page says so. The page is not added to the menu (the header shows the booking link of the booking app) and is closed to search engines.
  A site without the booking app is unchanged.

## 0.3.4

- The texts of the Website Kit Settings screen are written for the owner of a site: no file names, setting names or
  technical terms in the labels, help lines and messages. What a setting does for the site, and what happens when it is on or
  off, is said in plain words. The notes for people who write CSS are in a collapsed block "For advanced readers".
- Technical details of the page styles (file name, code of the version) are no longer shown on the settings screen.
- The reasons why the contact form is not shown are written in plain words and follow the language of the person who saves
  the settings.
- The messages that explain why a Custom CSS rule is not accepted use plain words.
- The language button now leads to the other language of the right page also when the address was typed as `/about.html` or `/index`.
- The Privacy page has a short neutral sentence that the site remembers the language you choose. A site gets it on the next
  update; a Privacy page that the owner edited is not overwritten, the new text is written next to it as a draft.
- All new texts are translated into Ukrainian.

## 0.3.3

The language button is a short code with the language name as a tooltip and leads to the same page in the other language.

## 0.3.2

The page language reaches the shop pages; menu labels follow the language of the header.

## 0.3.1

The version is tied to the shipped content, and the upgrade path is checked in CI.
