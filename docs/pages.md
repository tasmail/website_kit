# Standard pages

Website Kit ships four Builder pages in two languages, built from real block trees, three shared Builder Components and one
client script. Ukrainian is the default language and lives at the root; English lives under `/en`.

| Page | Ukrainian | English | Notes |
| --- | --- | --- | --- |
| Home | `/` (route `home`) | `/en` | hero, three cards, the live catalogue strip, the call to action |
| About | `/about` | `/en/about` | text, the contact facts, the call to action |
| Contact | `/contact` | `/en/contact` | the form, or the mail-to and phone block (see below) |
| Privacy | `/privacy` | `/en/privacy` | a template with placeholders, closed to indexing as shipped |
| Not found | `/404` (one page, both languages) | | the header, a short message and the footer, in the language of the request; never indexed |

Builder replaces Frappe's 404 template with one that has no navbar and no footer and looks for a published Builder Page with the route
`404`; `wk-notfound` is that page, so a mistyped address still shows the site's menu. A customer's own `404` page is kept: the
kit then writes its page as a draft with another route. A real miss answers HTTP 404 with the kit header and footer; opening `/404` itself answers 200 (it is an ordinary published page), with `noindex` and not in the sitemap.

The object names are fixed: Builder Pages `wk-<page>-<lang>`, Builder Components `wk-header-<lang>`, `wk-footer-<lang>` and
`wk-cta-<lang>`, and the Builder Client Script `WK Contact` (loaded by the two Contact pages only). The pages are written only
when Builder is installed; without Builder the kit still themes the site and nothing fails.

## How the pages are styled

Blocks carry layout only, and every value is a `--wk-*` custom property of the theming contract (`docs/theming.md`) or one of
its documented classes, so a preset change restyles all pages at once and no page holds a literal colour. Each page links the
kit's two stylesheets (`wk.css` and the generated `wk-theme*.css`) from its `head_html` through the Jinja function `wk_head`;
the Frappe Website Theme bundle is not loaded, which is why the pages are light. The illustrations are inline SVG made for the
kit, painted with the tokens; there is no image file, no photo and no web font request of their own.

Builder Tokens are not seeded: the generated theme file already defines every `--wk-*` property, and a second source of the
same values (Builder's `tokens.css`) would only have to be kept in step. In the editor use the custom value `var(--wk-color-primary)`.

## Jinja functions

Builder renders block text, attributes and `head_html` through Jinja. The pages call these functions (registered in `hooks.py`,
defined in `website_kit/jinja_api.py`); each escapes what it returns, never raises, and returns an empty string on an error:

| Call | Returns |
| --- | --- |
| `wk_head(lang, page)` | stylesheet links, `noindex` while the site is closed, hreflang pairs, Organization JSON-LD when the site is open, the guard client on the Contact page when the form is shown |
| `wk_header(lang)` | the content of the header: brand, the menu (the kit pages that exist, the Website Settings top bar items, the other language) and one account link (`/account`, the same for every visitor because Frappe caches pages by path and language only; the route decides per request, see `website_kit/account.py`: a guest goes to `/login?redirect-to=/account` and comes back, a Website User goes to `/me`, every other user to the Desk: Frappe's default path, else `/app`); the stock navbar calls the same function, so every page shows the same menu (see `docs/theming.md`) |
| `wk_footer(lang)`, `wk_text(key)`, `wk_url(key)` | the footer content (also the content of the stock footer template, so the footer is the same on every page; the Website Settings footer items follow the four links, its copyright text replaces the brand name in the last line and its address is shown under it), one text and one page URL in the language of the request |
| `wk_brand(lang)` | the brand name (Settings, else the app name of Website Settings, else the site name) |
| `wk_contact_list(lang, variant)` | the e-mail, phone and address entered in Website Kit Settings, as a list |
| `wk_contact_form(lang)` | the form, or the fallback block |
| `wk_contact_aside(lang)` | the contacts card next to the form (empty while the fallback shows them) |
| `wk_controller(lang)` | the data controller of the Privacy page, or its placeholder |
| `wk_privacy_captcha(lang)` | the reCAPTCHA paragraph of the Privacy page, only while the form exists |

No call returns an inline `style=` attribute (nor do the header and the footer): the look comes from the internal `wk-contact__*`
classes of `wk.css` (`__link`, `__list`, `__stack`, `__stack--tight`, `__flush`, `__small`, `__label`, `__trap`), so a page with a strict Content
Security Policy shows the same markup. `tests/test_shell_golden.py` pins the markup against release 0.3.5.

Release 0.3.6 removed the Online booking page of 0.3.5 (`wk-booking-uk`, `wk-booking-en`): the booking app shows its pages with the
site's header and footer itself and adds its menu entry as a Website Settings Top Bar Item. The patch `remove_booking_page_0_3_6`
deletes a page the kit wrote and nobody edited; an edited page is kept but unpublished and named in the note of the settings page.

## The sitemap and llms.txt for partner pages

A partner app (foss_booking) can offer a page to crawlers through the `website_kit_partners` entry (`path`, `indexable`). The kit adds
it to `sitemap.xml` (with today's date) and writes it into `llms.txt` only when all of this holds: a partner offers it, the entry says
`indexable`, "Allow search engines" is on in Website Kit Settings, and the site's robots rules (Website Settings) do not forbid the
path. In any other case the sitemap is untouched and `/llms.txt` is a plain 404.

The sitemap entry is added by the `update_website_context` hook (`website_kit/discovery.py`), for the sitemap page only, to the `links`
the served sitemap has already built. This is deliberate: a `page_renderer` for `sitemap.xml` would have to call Frappe's sitemap
and so would bypass Builder's own sitemap on Builder sites (Builder ships its own `www/sitemap`, installed after Frappe's, and it is
the one served; it leaves out pages closed to indexing). `llms.txt` is the www page `website_kit/www/llms.txt` with the controller
`website_kit/www/llms.py`.

## The catalogue strip

The Home page has a data script (`website_kit/pages/catalogue.py`) that reads the published Website Items: one query, at most 8
rows, no price lookup, ordered by ranking. The section is hidden (`wk_has_products` false) when Webshop is absent, the shop is
switched off in Webshop Settings, or no item is published, and a database error also renders nothing. Names, descriptions and
paths are escaped in the script, braces included, because Builder inserts a bound value as raw HTML. A page with a data script is
not page-cached by Frappe, so the strip always shows the current items.

## The contact form

The form posts to the stock `frappe.www.contact.send_message`, which validates the address, escapes the message, stores a
`Communication` and mails the address in Contact Us Settings. There is no new guest endpoint. It always goes through
`frappe_guard` (action `contact`): the markup is marked for the guard, the page script (`website_kit/pages/wk_contact.js`)
calls `FrappeGuard.request` and refuses to send when the guard client is missing, before 3 seconds have passed since the page
opened, or when the hidden trap field is filled.

**A form that posts without the guard does not exist.** The form is rendered only when all of these hold, otherwise the page
shows the e-mail and phone from Website Kit Settings instead (and the privacy page leaves out the reCAPTCHA paragraph):

- the `frappe_guard` app is installed;
- the guard **refuses** a failed check for the `contact` action: `guard_mode` (or `guard_actions.contact.mode`) in the site
  config is `enforce`. In `monitor`, the guard's default, it only logs and a post without a token would be stored, so the kit
  shows no form and makes no claim of protection (the privacy page leaves out the reCAPTCHA paragraph);
- usable reCAPTCHA v3 keys exist for the host the page is served on (below);
- Contact Us Settings is enabled and has one plain recipient address (`forward_to_email`; no list, no display name, never
  `foss.ua` or a subdomain, in any spelling).

Contact Us Settings follows Website Kit Settings: saving a contact e-mail there sets `forward_to_email` (only while it is empty
or still the address the kit wrote before). The stock contact page is reachable by anyone once enabled, so the kit enables it
only while the form is usable (guard installed, enforce, keys, a valid address) and disables it again on the next save or
migrate when that stops being true; `Contact form status` in Website Kit Settings says whether the form is shown and why not.
The acknowledgement e-mail, a mail to a stranger, is switched off when the kit takes the page over. An address at `foss.ua` or a
subdomain of it, a list of addresses or an address with a display name is refused.

**Platform requirement:** `guard_mode` `enforce` (or `guard_actions.contact.mode`) in the site config, and `guard_trusted_hops`
(otherwise the guard cannot tell the client address). The kit does not set them.

### Where the keys come from

1. **The customer's own keys**, entered in Website Kit Settings (a site key and a secret key, stored encrypted; both or neither).
   The customer registers their own domain with Google. Tokens are accepted from the host the request came to.
2. **Keys the platform put in the site config** (`guard_recaptcha_site_key`, `guard_recaptcha_secret`) when the guard's
   `guard_hosts` already names the host.
3. **The shared erp-crm.org keys** (the same site config names, provided by the platform) while the customer has entered none,
   on a host that ends in `.erp-crm.org` and equals the site's own name. A custom domain of the site does not get them (a token
   made on another host would be refused), so it shows the fallback.

### How the guard gets the keys without a change in the guard

`frappe_guard` reads `guard_recaptcha_site_key`, `guard_recaptcha_secret` and `guard_hosts` from `frappe.conf`, with an exact
host list. The kit's `before_request` hook (`website_kit.contact.before_request`) runs before the guard's `auth_hooks`, and for
the one request that posts to `send_message` it adds the keys of the site to the **request's own copy** of the config. Nothing
is written to the site config, the database or a log, and an error leaves the config as it was, so the guard decides with what
the platform configured. The page needs only the public key; the secret is decrypted only for that request (Frappe forbids
reading a password while a page renders).

Follow-up for `frappe_guard` (not done here, the guard repository is not changed by this pull request): a supported way to give
it per-site keys and suffix hosts would remove the dependency on the hook order. Either a hook (for example `guard_key_providers`)
consulted before the site config, or a rule "when `guard_hosts` is empty, accept the request's own host" together with a suffix
list (`.erp-crm.org`) that is matched against the site name, and per-site keys in `Guard Settings`. Also: the guard's mode is
the platform's (a new site starts in `monitor`, which logs and never refuses; the kit does not force `enforce`), and
`guard_trusted_hops` must be set on the platform, otherwise the guard cannot tell the client address.

## Privacy page

A template with placeholders. It names no controller until `Data controller name` is filled in Website Kit Settings, is not linked from the form until then, and shows
`[full name of the data controller]` and a bracketed line for the retention period, the legal basis and the contact for requests,
which the customer writes in the Builder editor. It claims only what the site does: the form data goes to the owner's e-mail and
is kept as an incoming message, and (only while the form is shown) that the form uses Google reCAPTCHA. The page is closed to
indexing as shipped; the legal text is the customer's.

## Upgrades and the customer's edits (policy 5.8)

Builder's own import of `builder_files` would overwrite an edited record whenever a newer file ships, so the kit does not use
that folder. It builds its objects from `website_kit/pages/specs.py` and writes them itself (`website_kit/pages/sync.py`), on
install, on migrate and when Builder is installed after the kit. It remembers per object what it shipped last
(`Website Kit Settings.pages_state`) and decides by `website_kit/pages/policy.py`:

| Situation | Action |
| --- | --- |
| the record is missing and was never shipped | create it |
| the record was deleted by the customer | leave it deleted |
| another page already uses the route | do not create, say so in the note |
| the shipped version did not change | nothing |
| it changed and the record is unedited (`modified` is the recorded one) | update in place |
| it changed and the record was edited, a page | write the new version as an unpublished draft `wk-<page>-<lang>-new-<hash>` on the route `kit-drafts/...`, once, and say so in the note |
| it changed and the record was edited, a component or the script | leave it and say so in the note |

The note is `Website Kit Settings.pages_note`. A page or component is edited as soon as it is saved in Builder, whatever the
change. Keep the block ids of a component stable across releases: the instances in pages point at them.

The home route is written to `Website Settings.home_page` and `Builder Settings.home_page` once, only where they are empty; a
customer who clears the field later is not overruled.

### The "Public website" switch

`Website Kit Settings.public_website` (Check, default on) decides whether the kit owns the home route of `/`. `pages/sync.py` reads it
(`public_website_on`) from the row of `tabSingles` itself, because `get_single_value` reads a Check that was never stored as 0; no
row (a site from before 0.3.9 that the patch has not reached) counts as on.

- On: `set_home_page` writes the home route as above. `after_install`, `after_migrate` and the hourly `heal` reach it through `sync()`.
- Off: `set_home_page` writes nothing, and `/` is released: it shows what Frappe shows without a kit home page (the login page for a
  guest, or the home page the site or the customer set). Only the home route of `/` is released: the kit's Home, About, Contact and
  Privacy pages stay published at their own routes (the Ukrainian Home page at `/home`) and stay in the menu and the footer. The
  header and footer are not touched: the stock pages (shop, login, 404) and the pages of other apps render in the kit shell,
  whatever the switch says.
- A change of the switch in the Desk runs `sync.follow_switch` from `on_update`: on writes the home route where the fields are
  empty (and records the once-marker `_home`: `set` when the kit wrote the route, `skipped` when the sync found every field filled by the customer); off removes it from the two fields only where they hold exactly the kit's route AND
  the marker says the kit wrote it (a home page the customer chose, or their own page with the route `home`, stays), and drops the
  marker. Both then clear the website cache, which also drops Frappe's cached home page, so no restart is needed.
- The patch `public_website_0_3_9` stores the switch as on for a site that has none stored, so a site that had the kit before 0.3.9
  keeps its home page. The default of the field does the same for a new install.

Known limits with the switch off, left as they are: the menu entry "Home", the brand link and the kit's language button name `/` as
the home page, so they lead to the site's own home (the login page for a guest), and the hreflang pairs of the Home pages name `/`
as the Ukrainian alternate of `/en` although the Ukrainian Home page is then at `/home`.

## The language of a signed-in customer

The language button of the kit leads to `?_lang=<code>` (or to the twin page), and every kit page (Home, About, Contact, Privacy,
in either language) writes the language of the page into the `preferred_language` cookie on each visit, for one year, so the cookie
always holds the language of the last kit page the visitor opened. Frappe reads `_lang` first and then, for a signed-in user, the
language of the User (else of System Settings); the cookie decides for guests only. So a customer who switched the language kept it
only on the page that carried `_lang`, and every link without it (the redirect to `/quotations/<name>` after a request, the cart, the
portal) showed the language of their profile again.

`website_kit/language.py` (a `before_request` hook, after Frappe has set the request language and before the page is built) sets the
request language to the cookie when all of this holds, and does nothing otherwise:

- the user is signed in and has the user type Website User (a user of the Desk, and a guest, keep Frappe's own choice);
- the request is a GET (or HEAD, which Frappe serves with the same renderer) for a page of the website: not `/app`, `/desk`, `/api`, `/assets`, `/files`, `/private`, `/socket.io`
  (`runtime.NOT_PUBLIC_PREFIXES`), and a form post or a call of the page's script keeps the language of the profile;
- the request has no `_lang` (an explicit `?_lang=` always wins);
- the cookie is one of the kit's languages, `uk` or `en`; any other value is ignored.

Nothing is written: the profile of the user and the cookie are not changed. The effective rule is "the language of the last kit page
visited": a customer whose profile language is English who opens the Ukrainian Home page gets the cookie `uk`, and the shop, the cart
and `/me` then show Ukrainian until they open a page under `/en` (or use the button). A customer whose browser has no cookie yet
keeps the language of their profile. While the cookie exists it outranks the profile language on the pages of the website: a change of
the profile language has no effect on them until the cookie is replaced or expires. The cookie belongs to the browser, so it survives
a sign-out, and another Website User who signs in in the same browser inherits it.

Only the request language of the page itself follows the cookie. The HTML of `/printview` is a page request and follows it; the
`/api` calls that the page makes keep the language of the profile, so a print preview can show a mix of the two languages. Frappe
keeps a rendered page by path and language, so the page of each language is a separate entry in its cache.

## Measured (Frappe 15.128.0, Builder 1.36.6, preset `clear`)

`scripts/check_pages.py` fetches each page and the stylesheets and scripts it links, and sums the gzip size of the documents.
CI runs it, and `scripts/axe_check.mjs` (axe-core in headless Chrome at 1440 and 390 px) and `scripts/form_check.mjs`. The
numbers of the run that produced this pull request are in its description. Web fonts are woff2 and are not in the sum: the
default preset names Inter, whose Latin and Cyrillic files are about 66 KB together, fetched by the browser only for the glyphs
the page uses.

## How a release reaches an existing site

`bench migrate` runs `after_migrate`, which applies the theme and then syncs the pages (`pages/sync.py`). The sync is keyed on the
content hash of each shipped object, not on the version: an object whose hash changed is updated in place while it is unedited, written
as an unpublished draft next to an edited page, and left alone (with a note) when it is an edited component. The version string still
has to move with the content: `website_kit/content_lock.json` pins a hash of the pages, templates, stylesheets and the guard script next
to `__version__`, `tests/test_content_lock.py` fails when they disagree, and CI compares the lock with the base branch of a pull request.
The sync leaves `{"version", "builder"}` under the key `_sync` of `pages_state`, so a site whose migrate never reached it can be told
from one that was synced; the migrate log prints one line with what was written. CI installs the previous release, switches to the new
code, migrates, and checks the shipped pages and the live header and 404 page ("Upgrade from the previous release").
