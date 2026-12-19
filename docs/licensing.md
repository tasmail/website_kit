# Licensing

Website Kit is licensed under the GNU Affero General Public License, version 3 or any later version (AGPL-3.0-or-later,
`LICENSE`). Every source file of the kit is covered by it without a per-file header: the licence of the repository applies,
and `hooks.py` states `AGPL-3.0-or-later`. Versions released before this change remain available under the MIT licence they
were published with.

## Files under another licence

- **Fonts** in `website_kit/public/fonts/` keep their own licence (SIL Open Font License 1.1), stored beside each family.
- **Derived files stay GPL-3.0.** Any file copied or derived from the Webshop app or ERPNext (both GPL-3.0) keeps the GPL-3.0
  licence and a header that says so, and lives in its own directory `website_kit/gpl/` with a `LICENSE` file. The kit has no such
  file today. The decision O5 of the analysis (the kit's own licence for the kit, GPL-3.0 for derived files in a separate directory) is
  pending a legal read; do not copy a Webshop or ERPNext file before that read.
- Frappe itself is MIT. The kit calls it through hooks and does not copy its files.

## Header policy

- No header in the kit's own files.
- A GPL-3.0 derived file starts with `SPDX-License-Identifier: GPL-3.0-or-later`, the name of the original file and its
  repository.
- A font file carries no header; its licence text sits in the same directory.
