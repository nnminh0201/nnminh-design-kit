# New-page gate: options by stack and the announcement

Moved out of `prototype/SKILL.md` step 4b unchanged. Read it when the request leads to a new page, before you announce it.

Read the app's shape first:

| Stack / app type | Option A means | Cost |
|---|---|---|
| `html`, `single` | New file `apps/<app>/<slug>/index.html`. The shared shell (header, nav, CSS, scripts) must be extracted first, or copied (drifts). | High; propose as its own plan |
| `html`, `multi` | One more page file in the existing shell, its entry in the app's route table, then the app's `build` and `check` commands | Low |
| `react`, `vue` (`spa`) | One route in the router plus one page component under `src/pages/` | Low |
| `vue` page in an `html` app (`type: "page"`) | One page app (`kitconf.py add-page --like <page app> --dry-run`) and one host page in the host app's shape (its row above), then the page app's and the host's `build` and `check` | Low to medium |

Announcement (AskUserQuestion, complete enough to decide without follow-up):

> **New page:** <name>
> - Purpose and entry point: <what it does; where the user clicks to get there>
> - Proposal: <file or route>, address <path>; sub-routes: `#/` (main), `#/<sub>` (list); unknown hash → app home
> - Shared with the app: shell and DS CSS of the same version; brand, mode, density; long-lived data in `localStorage` with prefix `<app>:`; hand-over data from other pages via `sessionStorage`
> - Cost: <app shape; extra size; follow-up work: build, route table, registry, cross-page tests>
> - Options: (A) own file or route · (B) screen inside the current file or page · (C) inside the current file now, split later
> - Recommended: <A/B/C> because <reason>

Default recommendation: A when the page has 3+ screens or its own flow, needs its own link, or the app is already `multi` or `spa`. B or C when the page is small (1–2 screens) and the app is `single`.

When the user chooses A:
- Slug: lowercase, hyphens, no diacritics.
- Hash routing (`#/…`) for every stack, so the static build opens from a folder. Route table at the top of the page script (`html`) or in the router (`react`, `vue`). `#/` is the default; parameters like `#/c/<id>`; unknown hash → app home; Back and Forward work without reload.
- Links between pages go through the app's route table with relative paths; never hard-code a site URL.
- The page opens directly from its link. Missing hand-over data → a valid empty state, no error.
- Add the entry point (nav item, chip) through the route table.
- Each `html` page file loads the DS CSS the way the app does (`css.load`, step 5) and carries the version label.
- Extra tests: open the link directly, reload keeps the screen, Back/Forward, unknown hash, moving between pages.

Unattended: create no new file or route; build as B and put the "New page" announcement with the A proposal at the top of the report.
