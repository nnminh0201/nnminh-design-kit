# Craft checklist (visual craft inside the DS)

Drawn from Butterick's *Practical Typography*, Laws of UX, WCAG 2.2 (W3C), the impeccable skill (`pbakaus/impeccable`, Apache-2.0, commit `66b4191`), Wathan and Schoger, "7 Practical Tips for Cheating at Design", and the book *Refactoring UI* by the same authors; except where noted, ideas rewritten in kit words for prototypes built with a DS (short phrases may echo a source). Credit and licence check: [NOTICE](NOTICE).
Attributions to Wathan and Schoger (CR-22, CR-23, CR-24, CR-27, CR-29) follow the principle names in the design spec and have not been checked against the article text. A human check should also confirm which of these ideas come from the free article and which only from the book. The *Refactoring UI* items (CR-33 to CR-36 and the added lines in CR-22, CR-23, CR-27 to CR-30 and CR-32) cite the book's chapter names, read through a public chapter summary and not the book text: the chapter is a pointer, not a checked page.
Read it in the critique mode of `review` ([critique.md](critique.md), with [heuristics-rubric.md](heuristics-rubric.md)) and in the craft pass of `prototype`. The measure for tier A is `validation.py craft` of `validate`.
Craft judges hierarchy, spacing, alignment, density and typography **inside the DS**: every fix is made of DS components and tokens. Craft never proposes a colour, font, radius, shadow or value the DS does not have, and it never edits the app. When the right fix needs a step the DS lacks, write that the DS has no such step and leave the decision to the DS owner.

**Reader note.** Aesthetic-Usability Effect (Laws of UX): people judge a good-looking screen as easier to use and forgive its usability problems. So a craft Pass never raises an H score, and a polished screen gets the same H1–H10 walk as a plain one.

## Tier A. Measured

`validation.py craft --app acme-web` measures the rows marked "yes" (widths 1280 and 390, first DS mode). Limits come from `ds.json > craft`; a key the profile does not declare uses the kit default, and the report says "default" beside it.

| Code | Item | Script | Threshold key |
|---|---|---|---|
| CR-01 | Font-size steps in one region | yes | `maxTypeSteps` (default 4) |
| CR-02 | Font-weight steps in one region | yes | `maxWeightSteps` (default 3) |
| CR-03 | Left-edge drift of blocks in one column | yes | `alignTolerancePx` (default 1) |
| CR-04 | Measure of reading text (characters per line) | yes | `measure.min`, `measure.max` (default 45 and 90) |
| CR-05 | Space inside a group against space between groups | yes | `groupGapRatio` (default 1.5) |
| CR-06 | Space above a heading against space below it | yes | `headingGapRatio` (default 1.0) |
| CR-07 | Rendered font size, space and radius sit on the DS scale | yes | scale from `tokens.roles.fontSize`, `tokens.scale.spacing` (first, then `tokens.roles.spacing`) and `tokens.roles.radius` |
| CR-10 | No DS card inside a DS card (see CR-21) | yes | none: any is a fail |
| CR-11 | No side-stripe border on a box (see CR-32) | yes | none: any is a fail |
| CR-12 | No overshooting (bouncy) easing outside the DS tokens (see CR-32) | yes | none: any is a fail |
| CR-08 | Contrast | read, not measured | result of `validate` (axe) and `A11Y-903` |
| CR-09 | Touch targets | read, not measured | result of `validate` and `A11Y-902` |

How to read the script report:
- A measured row becomes a status in `validation.py` (`_craft_row`): Pass when every check passes, Partly when some fail, Missing when all fail, N/A when there is nothing to measure.
- A region is a landmark, `section`, `dialog`, a DS card root or a direct child of the content root (`ds.json > craft.regions` replaces that list). Hidden, `opacity: 0`, zero-size and off-canvas elements add nothing, and a narrower block right-aligned in its parent's content box (`margin-left: auto`, not a written margin) is not a CR-03 left edge.
- A row with nothing to check is **N/A**, never Pass (a region with no text). An empty view gives N/A on CR-01 to CR-06 and Can't tell on CR-07 (nothing rendered to compare with the scale). Without a browser, every tier A row is **Can't tell**.
- CR-04 counts only text blocks of two lines or more; a label, a button or a one-line text is no measure. The 45 to 90 range follows Butterick ("Typography in ten minutes"); Impeccable's floor asks for a tighter body measure, so a DS can set its own in `ds.json > craft.measure`.
- CR-05 compares the median gap inside a group with the median gap between groups (Law of Proximity, see CR-20). When every gap is 0 (blocks glued together) CR-05 passes, so glued blocks are a visual check.
- CR-06 follows the Impeccable craft floor (`craft-floor.md`): a heading sits closer to the text it introduces than to the text before it, so it belongs to what follows. A heading with no previous sibling gives no CR-06 fact.
- On a flat page where `<main>` holds `h1` and `p` directly, each element becomes its own region, so CR-01 and CR-02 cannot fail there: they are N/A or Pass, never a fail. Judge the type steps of such a page by eye under CR-23.
- The Where and Worst text of the script report is English, whatever the project language; quote it as it is.
- CR-07 sees values set at run time, which the static scan cannot see. The script writes **Deviates from the DS** for it: that is a DS deviation, not a craft failure. Offer the audit mode; the fix is the audit's token mapping. A kind whose role is missing in `tokens.roles` (spacing: `tokens.scale.spacing` first, then `tokens.roles.spacing`) is Can't tell, with the role named. CR-07 also sees the values inside DS components (a component's own padding or radius), so a DS with an off-scale internal value deviates on every page; that is a DS deviation to audit, not a craft problem.
- CR-10 to CR-12 are the slop signs a script can see. CR-10 counts a DS card root (a class ending in `card`) that has a shown DS card around it. CR-11 counts a box at least 120 x 32 px with one left or right border of 3 px or more and no other border, outside navigation, tabs, menus and quotes (a state indicator there is allowed). CR-12 counts an element that animates with a `cubic-bezier` whose control points leave 0 to 1 and that is not a custom property of `:root` (a bounce token the DS declares is the DS's own choice). They have no `ds.json > craft` key: any one found fails, and the report writes no "default" beside them. A fail is still Should fix at most, and the fix is the one named under CR-21 or CR-32. A row with nothing to check (no card, bordered box or animation on the screen) is N/A, never Pass.
- CR-08 and CR-09 are not measured again: copy the status from the `validate` report (WCAG 2.2 SC 1.4.3 Contrast (Minimum), SC 2.5.8 Target Size (Minimum); kit rules `A11Y-903`, `A11Y-902`). Their findings keep the severity `validate` gives them. No `validate` report → Can't tell, and say which run would show it.

## Tier B. Named principles

Judge these by eye on the rendered screen, one status each. Each item names its principle and source; the wording is the kit's.

### CR-20 Proximity
- **Source:** Laws of UX, Law of Proximity; Impeccable, layout (group by meaning before adding containers).
- **How to check:** squint at the screen. Things that belong together (a label and its field, a title and its meta line) sit closer to each other than to the next group.
- **Fail signs:** a label as far from its field as from the field above; even gaps everywhere, so groups blur; a border or card added because the spacing does not group.
- **Fix with DS components:** a smaller DS space token inside the group and a larger one between groups (for example `--acme-space-2` inside, `--acme-space-6` between); the DS form-field component, which already pairs label and field.

### CR-21 Common region
- **Source:** Laws of UX, Law of Common Region; Impeccable, craft floor (a card nested in a card).
- **How to check:** each group has one boundary: one container, or clear whitespace. Look for a container whose only child is another container. `validation.py craft` measures the DS-card case (CR-10).
- **Fail signs:** a card inside a card; a bordered box inside a bordered panel with nothing between; several surface colours stacked on one group.
- **Fix with DS components:** keep the outer DS container (`acme-card`, a panel) and turn the inner one into a plain group with a DS space token or, where the DS has one, the DS divider.

### CR-22 One focal point per region
- **Source:** Wathan and Schoger, "7 Practical Tips for Cheating at Design" (hierarchy); Impeccable, critique rubric (one primary element, a few secondary, the rest quiet). (attribution unchecked)
- **How to check:** squint test: in each region, can you point at the one thing that leads in under a second? Do it again with colour taken away (a greyscale view of the screenshot): if the lead element is lost, colour was carrying the hierarchy, not size, weight and space. Also ask whether a quieter neighbour, not a louder lead, is the fix (Wathan and Schoger, *Refactoring UI*, ch. 2).
- **Fail signs:** a row of identical blocks with nothing leading; two elements of the same size and weight competing for first look; a page built only from identical cards, each with an icon, a title and a line of text.
- **Fix with DS components:** give the lead element the DS heading or display type role and the others the body or caption role; use the DS emphasis variant of the component (a featured card variant) only where the DS has one.

### CR-23 Visual hierarchy
- **Source:** Wathan and Schoger, "7 Practical Tips for Cheating at Design"; Impeccable, hierarchy (typeset: heading, body, label and metadata roles tell apart at a glance). (attribution unchecked)
- **How to check:** order the elements by importance, then by how loud they look (size, weight, colour). The two orders match. Adjacent roles are not so close that they read as one.
- **Fail signs:** everything at one weight; a label louder than the value it names; a small eyebrow or kicker above every heading; two text roles one step apart doing different jobs; a title sized by its tag level (`h1`, `h2`) when the content next to it should lead.
- **Fix with DS components:** the DS type roles (`--acme-font-size-*`, `--acme-font-weight-*`) and text colour tokens in their documented order; drop a decorative label rather than add a new size. The tag level stays right for assistive tech; only the DS type role changes how it looks (*Refactoring UI*, ch. 2, visual against document hierarchy).

### CR-24 Spacing rhythm
- **Source:** Impeccable, spatial (`layout.md`: a documented spacing scale, gaps that vary on purpose); Wathan and Schoger, "7 Practical Tips for Cheating at Design". (attribution unchecked)
- **How to check:** list the gaps you see. They come from few repeated steps of the DS space scale, with clear small and large steps.
- **Fail signs:** the same gap everywhere, so nothing groups or separates; many near-equal gaps (12, 14, 16) that look like one step; gaps CR-07 reports off the scale.
- **Fix with DS components:** two or three DS space tokens used by role (inside a group, between groups, between sections); DS layout components with built-in gaps.

### CR-25 Density
- **Source:** Impeccable, spatial (`layout.md`: density fits use frequency and decision complexity); kit rule `DEN-901` (one density level per app).
- **How to check:** compare regions with the same role (two tables, two forms, two card lists). Same role, same density: row height, padding, gaps.
- **Fail signs:** a compact table beside a roomy one of the same kind; a form whose sections switch padding; a dialog denser than the page it serves.
- **Fix with DS components:** the DS density level the app uses (`ds.json > theming.density`) for every region of that role; the component's own density variant, never a hand-set padding.

### CR-26 Simultaneous choices
- **Source:** Laws of UX, Hick's Law. Scored once: with H8 and the cognitive-load list of [heuristics-rubric.md](heuristics-rubric.md); write the finding there and put the H code in the note of this row.
- **How to check:** count the choices visible at one decision point (buttons, links, filters, menu items at the same level).
- **Fail signs:** eight or more equal choices at once; a recommended option not marked; every option of an advanced flow shown to a first-time user.
- **Fix with DS components:** group the rest in the DS menu or overflow component, where the DS has one; reveal steps with the DS stepper, tabs or disclosure; mark the recommended choice with the DS primary variant.

### CR-27 Button weight
- **Source:** Wathan and Schoger, "7 Practical Tips for Cheating at Design" (hierarchy of actions); Impeccable, critique rubric (one primary action, one or two secondary, the rest in a menu). (attribution unchecked)
- **How to check:** in each region or dialog, find the primary action. There is one, it looks the strongest, and the other actions are visibly quieter.
- **Fail signs:** equal-looking buttons side by side; two primary buttons in one region; a destructive action as loud as the main one; a solid danger button on a screen where deleting is not the main job.
- **Fix with DS components:** the DS button variants in order: primary for the one main action, secondary or outline for the next, ghost or link for the rest, the DS danger variant for a destructive one. A destructive action that is not the main job of the screen takes a quiet variant, and the solid danger variant waits for the confirmation step (*Refactoring UI*, ch. 2, action hierarchy).

### CR-28 Same role, same look
- **Source:** Laws of UX, Law of Similarity.
- **How to check:** elements that do the same job look the same on this screen and across the screens you saw; elements that do different jobs do not look alike (a link is not styled like body text).
- **Fail signs:** two status labels drawn two ways; a clickable card that looks like a static one; a link with body-text colour and no underline; every minor link in the loud link colour so the main action no longer stands out.
- **Fix with DS components:** the one DS component for each role (`acme-badge`, `acme-link`, `acme-card`) with its documented variants; for a minor link the DS quiet or inline link variant where the DS has one (*Refactoring UI*, ch. 4, not every link needs a colour).

### CR-29 De-emphasise with a quieter token
- **Source:** Wathan and Schoger, "7 Practical Tips for Cheating at Design". (attribution unchecked)
- **How to check:** secondary text (meta lines, help text, captions) is quieter through colour or weight from the DS, not only through a smaller size.
- **Fail signs:** a tiny font for every secondary line; small text that is hard to read while still competing in colour; a size below the DS caption role; plain grey text on a coloured surface; transparency (`opacity`, an alpha colour) used to fade text instead of a text token.
- **Fix with DS components:** where the DS has one, the secondary or muted text colour token, and the DS caption role; keep the size on the scale. On a coloured surface take the text token the DS pairs with that surface (*Refactoring UI*, ch. 2): a faded copy of the neutral grey does not follow theme, mode or brand.

### CR-30 Text blocks
- **Source:** Butterick, *Practical Typography* ("Typography in ten minutes", "Summary of key rules": line length, line spacing, centred text used sparingly, all caps only for short text); Impeccable, typeset.
- **How to check:** paragraphs are left-aligned, use the DS line-height token of their role, and body text is never set in all caps. Centred text is kept for short blocks (a heading, an empty-state line).
- **Fail signs:** centred paragraphs of three lines or more; justified text with uneven gaps; a body block in all caps; a line height set by hand; a large heading set with the line height of body text; letter spacing set by hand.
- **Fix with DS components:** the DS body text role with its line-height token; left alignment; keep all caps for short labels where the DS defines it. A heading takes the line-height token of its own heading role, tighter than body text (*Refactoring UI*, ch. 4, line height is proportional). Letter spacing belongs to the DS type role; check Vietnamese capitals with diacritics before widening them.

### CR-31 An icon earns its place
- **Source:** Impeccable, AI slop signs (`craft-floor.md`: glyph or emoji icons); WCAG 2.2 SC 1.1.1 Non-text Content (decorative content is hidden from assistive tech).
- **How to check:** every icon carries meaning (status, action, type) or sits next to a label that does. A decorative icon is hidden from assistive tech; an icon-only button has an accessible name.
- **Fail signs:** an icon beside every heading or list item that adds nothing; emoji or text glyphs used as icons; icons of mixed sets or stroke weights.
- **Fix with DS components:** the DS icon set and icon component; remove the decorative icon or mark it hidden; use the DS icon button with a label.

### CR-32 Decoration carries meaning
- **Source:** Impeccable, AI slop signs (`craft-floor.md`: gradient text, glow halos, glass as decoration, one-sided accent bars, ornamental numbers and chrome).
- **How to check:** each gradient, glow, shadow, tint and accent colour on the screen tells something (state, elevation, selection, category). If you remove it and nothing is lost, it is decoration.
- **Fail signs:** gradient or glow on many elements; an accent bar on one edge of every card (a side stripe is measured by CR-11); shadows on everything; section numbers with no sequence; charts or rings that fill the place of real content.
- **Fix with DS components:** the DS elevation and colour tokens only where they carry meaning (the DS selected or status variants); remove the rest. Never add a gradient, glow or shadow the DS does not define. A shadow comes from the DS elevation steps, and a higher step means the thing is closer to the user or can be moved or opened; a raised card that cannot be acted on has no business at a high step (*Refactoring UI*, ch. 6).

### CR-33 Labels serve the value
- **Source:** Wathan and Schoger, *Refactoring UI*, ch. 2 (labels). (attribution from a chapter summary, unchecked)
- **How to check:** look at every label and value pair (a detail list, a profile, a stat). Could the value carry its own meaning, so the label is not needed? Where a label stays, is it quieter than the value?
- **Fail signs:** a column of label then colon then value pairs in one size, weight and colour; a label as loud as the value; a label that only repeats what the value already says.
- **Fix with DS components:** fold the context into the value ("3 seats left" in place of "Seats: 3"); where a label stays, the DS caption or secondary text role for the label and the body or strong role for the value.

### CR-34 Borders come last
- **Source:** Wathan and Schoger, *Refactoring UI*, ch. 8 (fewer borders). (attribution from a chapter summary, unchecked) Relates to CR-21.
- **How to check:** for each line that separates two things, ask whether space, a different surface step or an elevation step would separate them as well.
- **Fail signs:** a border on every card, row, input and panel; a divider between list items that already have clear gaps; borders and shadows stacked on one element; a box drawn only to group two things that sit apart.
- **Fix with DS components:** the DS space tokens between groups first, then the DS surface or background steps, then the DS elevation step, and the DS divider or border only where none of them is enough (a table, a field edge).

### CR-35 Images keep their size and their text
- **Source:** Wathan and Schoger, *Refactoring UI*, ch. 7 (text on images, intended size, user-uploaded images). (attribution from a chapter summary, unchecked)
- **How to check:** look at every image and every icon. Text laid on an image reads the same on a light and a dark photo. No bitmap or small icon is blown up past its natural size. A picture a user can upload sits in a fixed frame.
- **Fail signs:** text straight on a photo with no overlay; a small icon scaled up to fill a block; a screenshot shrunk until its text cannot be read; an uploaded image that stretches the layout or fades into the page background.
- **Fix with DS components:** a DS overlay or scrim token under the text; a bigger icon placed inside a DS shape in place of a scaled glyph; the DS media or avatar frame with a fixed ratio and `object-fit`; for a pale uploaded image, a DS inner edge or elevation step in place of a new border colour.

### CR-36 Numbers and mixed sizes line up
- **Source:** Wathan and Schoger, *Refactoring UI*, ch. 4 (alignment, baseline). (attribution from a chapter summary, unchecked)
- **How to check:** in a table or list with numbers, do the figures line up on the right (or on the decimal point), so sizes can be compared at a glance? Where two text sizes sit on one line (a big figure and its unit), do they share a baseline?
- **Fail signs:** a column of amounts left-aligned and of different widths; a unit or label centred on a large figure instead of sitting on its baseline; digits that change width from row to row.
- **Fix with DS components:** the DS table cell alignment for numbers and the DS tabular figures where the DS defines them; baseline alignment (`align-items: baseline`) in the layout, with the DS type roles of the two sizes.

## Tier C. Project taste

Tier C has no CR codes: it reads DESIGN.md (`paths.design`) as craft.
- **`dos`:** each item keeps the `DM-n` code [critique.md](critique.md) gives it, with a status like any other item. Read it as a craft item: what it asks for, where on the screen it shows.
- **`references`:** a reference screen of the same type is the composition comparison: lead element, grouping, density. Name the difference in DS terms, not as taste.
- An item still marked `(observed: …)` is unconfirmed: Nice to have at most, and the note says it is unconfirmed.
- When a `DM-n` item says the same as a CR item, write the finding once under the CR code and cite the `DM` code in it. The merged finding takes the CR severity; the `(observed: …)` mark is only noted in it.
- The five kit-default `dos` (written by `design.py init`) take `DM-1` to `DM-5`, so a project's own `dos` start at `DM-6` unless the defaults are deleted.
- DESIGN.md gives intent only: the DS and the rules in force still win. No DESIGN.md → tier C is skipped; say so once.

## AI slop signs

Signs that a screen was assembled from defaults, from the Impeccable lists (craft floor, critique rubric, layout, finish reviewer) rewritten for DS work. Each sign is reported under its CR codes; there is no separate slop finding.

| Sign | CR code | How to see it |
|---|---|---|
| Everything at one weight, nothing stands out | CR-22, CR-23, CR-02 | Squint: no element leads; one weight token across the region |
| Card inside card | CR-21, CR-10 | A DS card or bordered box whose content is another one |
| Page structure made of identical icon, title and text cards | CR-22, CR-28 | A grid of identical blocks where the content is not equivalent |
| Decorative icon with no meaning, emoji or glyph as icon | CR-31 | An icon beside every heading or item; remove it and nothing is lost |
| Gradient, glow or glass applied everywhere | CR-32 | Gradient text, halo shadows, blurred panels on many elements |
| An accent bar on one edge of a box | CR-32, CR-11 | A one-sided border or inset bar on cards or alerts with no state behind it |
| A small kicker or eyebrow above every heading | CR-23 | A label above each section title that repeats or adds nothing |
| Section numbers with no sequence | CR-32 | 01, 02, 03 on sections a user can read in any order |
| Charts, rings or soft boxes that fill the place of real content | CR-32 | A sparkline or progress ring with no real value behind it |
| Everything centred | CR-03, CR-30 | Centred paragraphs, forms and lists; left edges that do not line up |
| Equal-looking buttons | CR-27 | Two or more actions in one region with the same variant |
| Label and value in the same size and weight | CR-33, CR-23 | A column of label colon value pairs where nothing separates the two |
| A border on everything | CR-34, CR-21 | Lines around every card, row and input where space or a surface step would do |
| Spacing that is the same everywhere | CR-05, CR-24 | One gap value between every element; groups do not separate |

## Status and severity

- One status per item, from "Item status" in `<kit>/skills/validate/references/a11y-web.md`: Pass, Partly, Missing, N/A, Can't tell. CR-07 alone keeps the script's words Deviates from the DS. Can't tell is never counted as Pass; N/A needs its reason.
- Report: a **Craft** table `Code | Item | Status | Note` after the screen checklist tables, one line per CR item (and the tier A rows of the script), a note for every status other than Pass. Craft findings join the one numbered list of findings of [critique.md](critique.md), with their CR code.
- Severity: a craft finding is **Should fix** at most, a measured fail too (a 130-character line is Should fix); CR-08 and CR-09 are the exception and keep the `validate` severity. Must fix stays with accessibility, the rules in force and experience (H scores). An `(observed: …)` item is Nice to have at most.
- CR-08 and CR-09 findings belong to `validate` and keep its severity; CR-07 is a DS deviation with an offer of the audit; CR-26 is scored with H8.
- No overall score and no percentage of items passed.
- A craft finding never asks for a value outside the DS, and never adds or changes a kit rule.
