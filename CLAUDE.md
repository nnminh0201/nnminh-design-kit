# CLAUDE.md – rules for developing the nnminh-design-kit repo

These rules are for work on this repository. They are not kit rules (those live in `rules/` and apply to projects that use the kit).

## Git

- Name a new branch after the work it carries: `<type>/<area>-<task>`. Type: `feat` (new skill, script or feature), `fix` (bug fix), `docs` (README, docs, site text), `rules` (kit rules in `rules/`), `tool` (tests, build, release scripts). Area: a skill name from `skills/` (`prototype`, `review`, …), `rules`, `presets`, `templates`, `scripts`, `site`, `docs` or `repo`. Task: 2–6 lowercase English words joined by hyphens. At most 60 characters; add `-2` if the name is taken. Examples: `feat/review-critique-mode`, `fix/rules-export-claude`.
- A session that was given a `claude/<random name>` branch proposes a name in this pattern once the work is clear, before the first push, and asks the user. If the user agrees: `git branch -m <new name>`, then `git push -u origin <new name>`. If not, keep the given branch and put the work in the PR title. Do not rename a branch that is already pushed or has a PR. One branch, one piece of work.
