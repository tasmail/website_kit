# AGENTS.md

Rules for agents and humans in this repository. The rules of `tasmail/erpnext-infra` (`AGENTS.md`, "How work is done" and "Cross-app
work") apply too: analysis, plan, independent review, pull request, merge and deploy only on the owner's command.

## The kit is the shell of the app set

- The kit owns the look of the public site: design tokens, presets, the Navbar and Footer web templates (`website_kit/website_kit/web_template/`),
  fonts and the language button. Other apps of the set do not ship a header, footer, tokens or style settings of their own, except the
  standalone embed page for other sites.
- The kit reaches a site through the standard mechanisms only: the Navbar and Footer templates assigned in Website Settings
  (`settings_sync.py`), the base stylesheet `wk.css` and the generated theme file `wk-theme.css` (`apply.py`, `THEME_FILE`), both linked by
  `runtime.update_website_context`. An app of the set extends `templates/web.html` and gets the same shell; there is no per-app shell hook.
- Hook the kit reads: `website_kit_partners` (`partners.py`: an app returns `{"label", "path", ...}`; the kit logs and skips a broken
  partner). Target use: the sitemap and `llms.txt` only. The kit never imports another app, and names of other apps do not appear in the
  kit's hook names, templates or CSS.
- Kit pages depend on no partner app: with no partner installed every kit page renders as before (`tests/test_partners.py`,
  `tests/test_discovery.py`), and a partner never makes a kit page fail. `tests/test_contract.py` checks that the documented theme names
  (`docs/theming.md`) match the code.
- No inline `style=` attributes and no inline scripts in the markup the shell emits (header, footer, language button); use classes in the
  kit stylesheet. Known debt (to be removed, not copied): `style=` in `website_kit/pages/markup.py` and `website_kit/jinja_api.py`; the
  menu use of the partner hook (`_with_partners`, `jinja_api.py`); the hook `foss_booking_brand_colour` with `integration.py`;
  `wk_booking_embed`; and the "Online booking" page. The booking redo removes them (`tasmail/erpnext-infra`, `docs/booking/plan.md`,
  section 0c: the menu entry becomes a Top Bar Item).
- A change to the header, footer, tokens or presets is checked on the assembled site (`kitdemo.erp-crm.org` or a dev bench with Webshop and a
  partner app) AND on a partner page such as `/book` before merge, at 1280 and 375 px, in `uk` and `en`; the screenshots go into a PR
  comment that names the head SHA.

## Tests (run before every push; CI runs them on the exact head)

```
pip install ruff==0.17.0 pytest==9.2.0 pytest-cov==7.1.0 jinja2 fonttools brotli
ruff check . && ruff format --check .
pytest --cov
python scripts/check_version_bump.py origin/main
```

- Unit tests (`tests/`) need no bench. Integration tests (`website_kit/website_kit/doctype/website_kit_settings/test_*.py`) need a bench
  site with Builder and `frappe_guard`: `bench --site <site> run-tests --app website_kit` (CI does this on a clean Frappe 15 bench).
- A change to shipped content (pages, templates, CSS, guard) must raise `__version__`: `scripts/check_version_bump.py` fails otherwise
  (see `docs/releasing.md`).
- Indentation is tabs; `ruff format` enforces it. The repository also has `.pre-commit-config.yaml`.

## Pull requests

- Branch from `origin/main`; never push to `main`; check `gh pr view <n> --json state,headRefName` before touching an existing PR.
- English in code, comments, commits, PR text and docs. No AI attribution, no session links. Screens and texts for site owners carry no
  technical names or commands (`tests/test_customer_wording.py`).
- One logical change per commit. Merge only on the owner's command, only the reviewed head, with CI green.
