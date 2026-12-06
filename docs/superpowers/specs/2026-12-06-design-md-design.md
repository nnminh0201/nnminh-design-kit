# DESIGN.md: design intent for the designer's and the developer's agents

Status: draft, waiting for the owner's approval. Open question on states answered by the owner on 2026-12-06 (DESIGN.md decides look, not existence).

## Intent and why
Two agents build screens that use the right tokens and components but do not look like the product:

- **The designer's agent** (inside a kit project) builds a new screen with no reference. It follows the DS and the rules, yet hierarchy, density, layout and spacing rhythm differ from the rest of the product. `validate` and `review` check rules, not "does this look like our product", so nothing catches it.
- **The developer's agent** (in the developer's repo, from a handoff package) builds correctly where the package has a spec and anatomy. It goes wrong in the parts that were **not designed**: screens, states, viewports or modes that the prototype does not show. The package has no general design rules to reason from, so the agent guesses.

The kit has no source that says how the product is put together. Inspired by Shopify's theme `DESIGN.md` (a root Markdown "design contract" that agents read before they style, and update when the direction changes), the kit adds a `DESIGN.md` at the project root: design intent and composition rules in words, plus a short list of approved **reference screens** that agents open and imitate. `handoff` packs a self-contained copy so the developer's agent has the same rules for what the spec does not cover.

## Goals
- One file at the project root, `DESIGN.md`, that any agent can read (kit skill or not): thesis, brand and feel, composition, which pattern for which situation, beyond-the-prototype rules (empty, error, loading, dark mode, other viewports), dos and don'ts, reference screens.
- A generated block inside it that indexes token roles, components and patterns and the `must` rules **by name**, pointing to their sources, refreshed by a script.
- The kit drafts the hand-written part from approved material; a designer confirms it. Inferred items stay marked until confirmed.
- `explore`, `prototype` and `mockup` read it before they build; the project `CLAUDE.md` points to it.
- `handoff` packs a self-contained `DESIGN.md` (token values resolved, reference screens as links) and `AGENTS.md` in the package says when to use it.
- Changes to the intent go through the decision log, like every other design decision.

## Non-goals
- An automated check of "looks like the product" (screenshot similarity, layout scoring).
- Replacing `ux-principles.md`, `constraints.md`, the rules registry, `catalog.md` or spec and anatomy. DESIGN.md points to them; it does not absorb them.
- Importing or exporting other tools' DESIGN.md dialects (Google Stitch and similar).

## Anti-goals (failure even if it works)
- **A second source of token values in the project.** The project copy names tokens; it never holds values. Only the packed copy for developers holds resolved values (from the same resolver as `tokens.json`).
- An inferred intent presented as agreed. Unconfirmed items keep their `(observed: <source>)` mark, as in `context`.
- A file that grows into a DS manual. Over 50 KB is a warning; the generated block lists names, not documentation.
- Skills that stop working when a project has no DESIGN.md. Missing → they work as today and suggest `context`.
- Reference screens that ship images in the package. The package keeps its "no screen images" rule; references are Figma links or routes.

## Approaches considered
- **A.** New `DESIGN.md` at the root, owned by `context`: generated index + hand-written intent, drafted from approved screens, packed by `handoff`. Fixes the scattered sources; prose alone may not fix "does not look like the product".
- **B.** No new file: add `design-intent.md` to `product-context/`, composition rules to the registry, export them into the package `AGENTS.md`. Less new surface, but sources stay scattered and agents outside the kit do not know the file.
- **C. Chosen by the owner:** A plus a **Reference screens** section: 3 to 6 approved screens, each with one line saying what it shows. Examples beat prose for the failure the owner sees; the kit already has captures and Figma links to point at.

## Design

### The file
`DESIGN.md` at the project root (`kit.config.json > paths.design`, default `DESIGN.md`), in the project language. Sections, in this order (headings from locales, vi and en):

1. **Brand and feel**: what the product is for, for whom, how it should feel. Short; links to `product-overview.md` for the rest.
2. **Design thesis**: one sentence linking the brand to the visual system.
3. **Composition**: page structure, density, hierarchy (what is loud, what is quiet), spacing rhythm, alignment, how much on one screen. Each rule names the tokens or patterns it uses.
4. **Patterns by situation**: which DS component or page pattern for which job (list vs table, dialog vs page, where the primary action goes).
5. **Beyond the prototype**: rules for what was not designed: empty, error, loading, long content, dark mode, smaller and larger viewports, a new screen of a known type.
6. **Dos and don'ts**: checkable statements ("one primary button per view", not "keep it clean").
7. **Reference screens**: 3 to 6 entries; each: name, app and route (or screen id), Figma link when there is one, capture path in the project when there is one, and one line "shows: …". Only screens that passed `validate` or were approved through `explore`.
8. **Generated index** between `<!-- kit:design:begin -->` and `<!-- kit:design:end -->`: token roles and scale prefixes (`ds.json > tokens`), components and patterns (`catalog.json` or `catalog.md`), the `must` rules (id and title, from `rules.py`), and the sources to read for details. Names only. A line above it says it is generated and must not be edited by hand.

Each hand-written item is either confirmed or marked `(observed: <source>)`. Sections 1 to 6 carry `<!-- fill: … -->` prompts until written, like the other context files.

Confirmation (Claude's call, see "Calls made"): a section is confirmed by `design.py confirm <section> --by "<name>"`, which writes a line `<!-- kit:design:confirmed <section> by <name> on <date> -->` under the section heading. A later change to a confirmed section needs an approved decision; the edit cites its id and the confirm line is rewritten. `check` reports sections without a confirm line as unconfirmed, whatever their marks say.

With more than one DS profile (`apps[].ds`), the generated index has one sub-section per profile; the hand-written sections are shared and may say "web:" / "mobile:" where they differ.

### Script
New `skills/context/scripts/design.py`:
- `init`: write the skeleton when the file is missing; never overwrite. `context.py init` calls it.
- `update`: rewrite the generated block from the current DS profile(s), catalogue and rules. Idempotent.
- `check`: file present, markers present, generated block current (same output as `update` would write), reference screens point at existing routes or captures, size under 50 KB (warn), prompts left (warn), count of `observed` items (info). `context.py check` and `summary` include it.
- `draft`: print the material an agent needs to draft sections 1 to 7: product overview, UX principles, constraints, approved and implemented decisions, chosen explorations, validated apps and their screens with capture paths. The agent writes the draft; the script does not invent prose.
- `pack --app <id> --out <file>`: write the self-contained copy for a package, scoped to the package app's DS profile and the `must` rules for that app:
  - only **confirmed** sections; unconfirmed sections and `observed` items are left out, with a WARN that names them. No confirmed section at all → nothing is packed (WARN), and AGENTS.md gets no DESIGN.md line.
  - token names that the confirmed sections cite get their resolved value next to them (light mode, the `write_tokens` resolver). Prefixes in the index stay prefixes and point to `tokens.json` when the package has it. No full value dump, so the file stays small and `tokens.json` stays the value source.
  - links to project files become plain text; reference screens become Figma links or package routes.
  - a line at the top: generated from the project DESIGN.md on <date>; do not edit here.
- `--selftest`, like the other scripts.

### Who writes it and when
- `context`: new section in `SKILL.md`: set up DESIGN.md (`init`, `draft`, the agent drafts, the designer confirms each section; confirmed items lose the `observed` mark). Changing the intent: record a decision (proposed → approved by a named person), then edit the section and cite the decision id.
- `explore`: after `choose`, when the chosen direction changes composition or adds a pattern, propose the DESIGN.md change as a `proposed` decision and ask; never edit DESIGN.md silently.
- `document` and `sync`: after a token, component or rule change, run `design.py update`.
- `rules.py add`/`remove` of a `must` rule: the next `design.py check` reports the block as stale; `context` refreshes it.

### Who reads it
- `templates/CLAUDE.md` section 2 (source of truth): DESIGN.md gives intent, composition and reference screens; the DS profile and the bundle still win on names and values; rules win over DESIGN.md when they disagree. `kickoff` writes it into new projects; existing projects get it through the changelog note.
- `explore`, `prototype`, `mockup`: step 0 reads DESIGN.md (sections 2 to 7) and opens at least one reference screen of the same screen type when there is one. Missing file → continue and suggest `context`.
- `review` critique mode: uses section 6 as extra checklist items. (Small; can be cut if the plan grows.)

### Handoff
- New `handoff.design` (default `true`): when the project has DESIGN.md, `pkg.py finalize` runs `design.py pack` into the package root `DESIGN.md`.
- `AGENTS.md` in the package: the build sources gain a line, after the existing ones: DESIGN.md decides **how** something looks, never **whether** it exists (owner's decision, 2026-12-06). Whether a screen, state, message or behaviour exists still comes only from the spec, anatomy, prototype or a BA answer in `gaps.md`; the 0.14.0 "do not invent" rules (`handoff.agents.buildRules`) stay as they are. Once something exists and has no design (a state the spec names but does not draw, a viewport or mode the prototype does not show), build it by DESIGN.md and its reference screens. Spec and anatomy win over DESIGN.md where they speak.
- Section 5 of the project DESIGN.md ("Beyond the prototype") is worded the same way: rules for how undrawn states look, not a list of states every screen must have.
- File reference checks include the package DESIGN.md. Reference screens point to Figma or to routes in the package prototype; a reference outside the package becomes its Figma link or is dropped with a WARN.

### Config, locales, docs, version
- `kit.config.json`: `paths.design`, `handoff.design`; documented in `docs/config.md` (table and files list).
- Locales vi and en: `context.design.*` (headings, prompts, generated-block texts), `handoff.agents.srcDesign`.
- README (skills table line for `context`, "People decide" unaffected), `site/CONTENT.md` only if it lists context files.
- Version 0.15.0, CHANGELOG entry in the house style (why, then per-skill changes, then upgrade notes).

## Calls made by Claude (owner to check)
- Confirmation is per section, with a name (`design.py confirm --by`), not a decision per section; changes after confirmation need a decision.
- The packed copy carries confirmed sections only; nothing is packed when no section is confirmed.
- The packed copy resolves only the token names the sections cite; prefixes point to `tokens.json`.

## Left to the builder
- Exact wording of prompts, headings and AGENTS lines (vi and en), within the house style.
- How `check` decides the generated block is current (regenerate and compare is fine).
- Whether `draft` prints Markdown or JSON.
- Whether `review` critique mode reads section 6 in this version or later.
- Selftest fixtures.

## Verification
- `design.py --selftest`, `context.py` check and summary, `pkg.py --selftest` (packed file present, values resolved, no images, AGENTS line present only when DESIGN.md is packed), `rules.py` unaffected.
- `tests/e2e.py` still passes.
- Manual: a sample project with no DESIGN.md runs `explore`, `prototype`, `handoff` unchanged.
