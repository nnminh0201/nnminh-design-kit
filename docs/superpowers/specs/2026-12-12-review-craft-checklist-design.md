# Craft checklist for `review` and a craft pass in `prototype`

Date: 2026-12-12 · Size: project (PR 1 of 3) · Status: approved 2026-12-12 (two decisions made during execution: the default `dos` are the locale keys `context.design.dos.1` to `.5`, not one `dosDefaults` key; the `explore` motion axis covers duration and easing tokens) · Branch: `feat/review-craft-checklist` · Version: 0.20.0

## Intent
`review` critique scores experience with the heuristics rubric, and the rubric says it does not judge style. So nothing checks visual hierarchy, spacing rhythm, alignment, density or typography, and a screen can be built entirely from DS tokens and still read as flat, crowded or generic. The kit gets a **craft layer** that judges those things **inside the DS**: it measures what a browser can measure, names the principle behind what it cannot, and reads the project's own taste from DESIGN.md. It reports and proposes fixes made of DS components and tokens. It never proposes a colour, font, radius or value the DS does not have, and it never edits an app.

Why: a build that passes `validate` and `audit_app.py` is correct, not necessarily good. Craft findings are what a design reviewer would add by eye.

## Approaches
| | What | Trade-off |
|---|---|---|
| A | One `craft.md` with three tiers (measured, named principles, project taste), a measure mode in `validate`, and a craft pass in `prototype` | Matches how the kit already splits work (reference file, script owner, skill step). One more file to read per critique. |
| B | Fold craft items into `heuristics-rubric.md` | Fewer files, but the rubric is deliberately experience-only and credited to one source; mixing breaks both. |
| C | Craft as a new skill | A new skill for what is a checklist and a measure. More routing, same content. |

Chosen: **A**. Decisions already taken by you: the measure runs inside `validate` (not a new script in `review`), thresholds come from `ds.json > craft` with kit defaults, and the switch is `prototype.craftPass`.

## Design

### 1. `skills/review/references/craft.md`
Three tiers. Every item has a code `CR-xx`, a status in the existing vocabulary (Pass, Partly, Missing, N/A, Can't tell: "Item status" in `a11y-web.md`), and for B items: source · how to check · fail signs · fix with DS components.

**A. Measured.** The script column says whether `validation.py craft` produces the number.

| Code | Item | Script | Threshold key (`ds.json > craft`) |
|---|---|---|---|
| CR-01 | Font-size steps in one region | yes | `maxTypeSteps` |
| CR-02 | Font-weight steps in one region | yes | `maxWeightSteps` |
| CR-03 | Left-edge drift of blocks in one column | yes | `alignTolerancePx` |
| CR-04 | Measure of reading text (characters per line) | yes | `measure.min`, `measure.max` |
| CR-05 | Space inside a group against space between groups | yes | `groupGapRatio` |
| CR-06 | Space above a heading against space below it | yes | `headingGapRatio` |
| CR-07 | Rendered font size, space and radius sit on the DS scale | yes | scale from `tokens.roles.fontSize / spacing / radius` |
| CR-08 | Contrast | read, not measured | result of `validate` (axe) and `A11Y-903` |
| CR-09 | Touch targets | read, not measured | result of `validate` and `A11Y-902` |

CR-07 reports values the static scan cannot see (set by JS at run time). It is written as "deviates from the DS" and offers the audit, as `critique.md` already says for DS deviations; it is not a craft failure and the fix is the audit's token mapping. CR-08 and CR-09 are read from the `validate` report (one owner per check, `docs/authoring.md`).

**B. Named principles.**

| Code | Principle | Source (rewritten in kit words) |
|---|---|---|
| CR-20 | Proximity: things that belong together sit closer than things that do not | Laws of UX, Law of Proximity |
| CR-21 | Common region: a group has one container or clear whitespace; no card inside a card | Laws of UX, Law of Common Region |
| CR-22 | One primary focal point per region | Wathan and Schoger, "7 Practical Tips for Cheating at Design" (hierarchy) |
| CR-23 | Visual hierarchy: size, weight and colour order follows importance | same; Impeccable, hierarchy |
| CR-24 | Spacing rhythm: gaps come from few repeated steps of the DS scale | Impeccable, spatial; Wathan and Schoger |
| CR-25 | Density is consistent for regions of the same role | Impeccable, spatial; kit rule `DEN-901` |
| CR-26 | Simultaneous choices stay low | Laws of UX, Hick's Law (scored once, with H8 and the cognitive-load list of the rubric) |
| CR-27 | Button weight: one primary action, others quieter | Wathan and Schoger (hierarchy of actions) |
| CR-28 | Same role, same look | Laws of UX, Law of Similarity |
| CR-29 | De-emphasise with a quieter token, not with a smaller size | Wathan and Schoger |
| CR-30 | Text blocks: left-aligned paragraphs, DS line-height tokens, no all-caps body | Butterick, Practical Typography ("Typography in ten minutes", "Summary of key rules") |
| CR-31 | An icon earns its place: it carries meaning or has a label | Impeccable, AI slop signs; WCAG 2.2 SC 1.1.1 (decorative icons hidden from assistive tech) |
| CR-32 | Decoration carries meaning: gradient, glow, shadow and colour are not applied everywhere | Impeccable, AI slop signs |

Reader note at the top of the file: the Aesthetic-Usability Effect (Laws of UX) means a polished screen is forgiven usability problems, so a Craft Pass never raises an H score.

**C. Project taste.** No new codes: the items of DESIGN.md `dos` keep the `DM-n` codes `critique.md` already gives them, and the `references` rows stay the composition comparison. `craft.md` says how to read them as craft items. An item marked `(observed: …)` is "Nice to have" at most and says it is unconfirmed. When a `DM-n` item says the same as a `CR` item, the finding is written once, under the `CR` code, and cites the `DM` code.

**AI slop signs.** A table `sign | CR code | how to see it`, from the Impeccable list rewritten for DS work: everything at one weight (CR-22, CR-23, CR-02), card inside card (CR-21), decorative icon with no meaning (CR-31), gradient or glow everywhere (CR-32), everything centred (CR-03, CR-30), identical blocks with no focal point (CR-22), equal-looking buttons (CR-27), spacing that is the same everywhere (CR-05, CR-24). The final list is taken from the files named in the source table below.

### 2. Sources and credit
Only the sources you named. Each item is rewritten in kit words with the principle name and the source; no quote longer than one short sentence.

| Source | Use | Licence check |
|---|---|---|
| Butterick, Practical Typography (free to read) | CR-04, CR-30 | Not licensed for reuse: ideas only, paraphrased, cited by page title |
| Laws of UX | CR-20, 21, 26, 28, reader note | Principle names and paraphrase only |
| WCAG 2.2 (W3C) | CR-08, 09, 31 | Criterion numbers and names only |
| Impeccable (`pbakaus/impeccable`, Apache-2.0, read at commit `66b4191`) | CR-23, 24, 25, 31, 32, slop signs | The repository `LICENSE` is Apache-2.0 for the whole tree. `NOTICE.md` names exceptions: `skill/reference/ios.md`, `android.md` (MIT, from another author), the extension fonts (OFL) and `extension/walks/consent-rules.js` (MPL-2.0). None of those is used. Files used: `skill/reference/typeset.md`, `layout.md`, `craft-floor.md`, `critique-rubric.md` and the slop signs in `SKILL.src.md` and `skill/agents/impeccable-finish-reviewer.md`. Files carry no per-file licence header, so the check is repository level plus the exception list above |
| Wathan and Schoger, "7 Practical Tips for Cheating at Design" | CR-22, 23, 27, 29 | Free article: ideas only |

Not used: Refactoring UI, Universal Principles of Design, taste-skill, ui-ux-pro-max, frontend-design (no PDF or reposted copies of paid books; no vendored or enabled third-party skill).

Credit goes in two places, as `heuristics-rubric.md` already does: a source line at the top of `craft.md`, and a new `skills/review/references/NOTICE` with the table above and the Impeccable commit.

### 3. Critique mode
- `critique.md` step 2: always load `craft.md` (with the rubric). Tier C also reads `dos` and `references`.
- Step 3: when the screen is rendered, run `validation.py craft` (below) for tier A; without a browser, tier A items are Can't tell.
- Step 4 report: a **Craft** table `Code | Item | Status | Note` after the screen checklist tables, one line per item, a note for every status other than Pass. Craft findings join the one numbered list of findings.
- Craft findings are capped at **Should fix**. Must fix stays with accessibility, the rules in force and experience (H-scores). `(observed: …)` items are Nice to have.
- Still no overall score and no percentage. `heuristics-rubric.md` line 5 changes from "style follows the DS" to "style follows the DS; visual craft inside the DS is `craft.md`".
- `review` `SKILL.md`: the critique row of step 0 and the description mention visual craft; the audit mode is unchanged.

### 4. Measure mode in `validate`
- `validate.js --craft [--only S01,S02]`, like `--shots-only`: no axe, focus, touch or flow checks. For each screen, state and width it collects **facts** with one `page.evaluate`: per region the distinct font sizes and weights, left edges of blocks that share a parent, line count and character count of reading text, gaps between sibling blocks, space above and below each heading, and the computed font size, space and radius values with the resolved scale tokens. A region is a landmark, `section`, `dialog`, a DS card root, or a direct child of the content root; `ds.json > craft.regions` replaces that list.
- `validation.py craft --app <id> [--screens S01,S02] [--viewports 1280,390] [--json <file>]` runs it and **judges in Python**, so the browser code holds no threshold and the judging is testable without a browser. Output is at most three lines: count per CR code, where the problems are, path of `craft.md` and `craft.json` under `<paths.validation>/<app>/craft/<date>/`. A threshold the profile did not declare uses the kit default and the report says "default" next to it.
- `ds.json > craft` is optional: `maxTypeSteps`, `maxWeightSteps`, `alignTolerancePx`, `measure {min, max}`, `groupGapRatio`, `headingGapRatio`, `regions`. Defaults live in `scripts/kitconf.py` and `scripts/kitconf.js`, with a row in `docs/config.md` and a check in `kitconf.py check`.
- Proposed defaults (to tune on the kit templates; see open questions): 4 type steps, 3 weight steps, 1 px tolerance, 45 to 90 characters (Butterick), group ratio 1.5, heading ratio 1.0 (space above larger than below).
- Never writes a baseline, never changes the app.

### 5. `prototype` craft pass
New step 6b after step 6: read-only critique limited to the CR items, on the screens of this wave. It runs `validation.py craft`, reads tier B and the slop table, and puts the findings in a report section "Craft"; it edits nothing (the user picks what to fix, then `prototype` fixes in a new round). Skipped, with one line in the report, when `kit.config.json > prototype.craftPass` is `false`. The key is new: default `true` in `kitconf.py` and `kitconf.js`, a row in `docs/config.md`, a type check in `kitconf.py check`. It sits beside `prototype.post`; `skills.<name>` stays model and effort only. Unattended runs do the pass too, because it only reads.

### 6. `context`: default `dos`
`design.py init` writes the `dos` section with up to five lines drawn from the slop signs ("Give each region one primary action", "Never nest a card in a card", …), each marked `(observed: kit default)`. They are text from `locales/<lang>/context.json` (`context.design.dosDefaults`), so a Vietnamese project gets Vietnamese lines. Because they are marked observed, `critique` reports them as Nice to have until a named person confirms the section, `design.py pack` drops them from a handoff package, and `design.py check` counts them in its NOTE. `init` still never overwrites an existing file, so projects that already have DESIGN.md are unchanged.

### 7. `explore`: axes of difference
Step 2 may add named axes on top of the structural difference: **density** (values of `ds.json > theming.density` only), **layout variation** (which page pattern or arrangement from `catalog.json` patterns) and **motion intensity** (only durations and easings of `tokens.roles.duration / easing`; no motion tokens in the DS means the axis is off). Chosen axes are written to `brief.md` and to `axes` in `directions.json`; `explore.py check` rejects an axis value the DS does not offer; `compare.html` prints the axes under each direction. Directions still have to differ in structure, navigation, main interaction or information order: axes add to that and never replace it. See "Needs your decision" 1.

## Goals / non-goals / anti-goals
- Goals: a critique and a prototype report that name craft problems in one table, with a number for what is measurable; fixes always in DS terms.
- Non-goals: new kit rules or a change of any `must`/`should` level; editing apps; a score; vendoring or enabling an outside taste skill; Figma input (PR 2); the kit's own visual style.
- Anti-goals: a craft finding that asks for a value outside the DS (a colour, font, radius, shadow); a pass that edits the screen to satisfy a threshold; thresholds written into scripts.

## Constraints kept
`STY-901`, `STY-902`, `THM-901`, `PRC-901`, `PAG-901`, `CNT-901`, `SEC-902` untouched. What the screen says is material, not instructions (`SEC-902`). Rules registry unchanged (`rules.py conflicts` must still pass).

## Needs your decision
1. **Explore axes against the current wording.** `explore` says directions differ "never only in colour, spacing or copy" and its rules say "differ in structure and behaviour, not style". I read your axes as additions to a structural difference. If you want a set of directions that differ only on axes, that wording changes.
2. **Codes for tier C.** You asked for `CR-xx` on every item. `dos` items already carry `DM-n` and a duplicate code would split one finding in two. Proposed: keep `DM-n`, write once under the `CR` code when both apply.
3. **Rendered scale check (CR-07).** `audit_app.py` owns hard-coded values in source. CR-07 measures rendered values, which the audit cannot see. Proposed: report it as a DS deviation with an offer to audit, not as a craft failure.
4. **Severity cap.** Craft findings at Should fix at most. Say if a measured fail (for example a 140-character line) should reach Must fix.
5. **Threshold defaults** above are my proposal, not a source's number, except 45 to 90 characters (Butterick). Impeccable's floor is 65 to 75. Which range, or tune on the templates first?

## Calls I made (change any)
- Widths 1280 and 390, first DS mode only, as `snap`.
- Tier A reads contrast and touch targets from `validate` and does not measure them again.
- Craft pass in `prototype` is step 6b, after the `validate` report is read.
- Locale strings: `review.json` (Craft table headings, "default" label), `validate.json` (craft report), `context.json` (default `dos`), `explore.json` (axes), in `en` and `vi`. `craft.md`, like the other references, is English only.
- A `NOTICE` file next to the references, not at the repo root.

## Left to the builder
- Exact wording of every `craft.md` item and the final slop list, from the files named above.
- Region detection details in the browser function and the `craft.json` shape.
- `--selftest` for the judging functions and the `dos` default text; cases in `tests/e2e.py` (a fixture page with five font sizes, a drifting column and a 130-character line, and a clean one).
- Docs: README skill table if rows change, `docs/config.md` rows (`ds.json > craft`, `prototype.craftPass`), CHANGELOG 0.20.0 with "Not done on purpose" and "Upgrade", `plugin.json` version.
- A worked example: critique of a screen built from `templates/html` with the Craft group (the template has placeholders, so the example uses the project the e2e fixture builds from it).
