---
id: PRC-902
title: Name a branch after the work it carries
category: process
layer: kit
applies_to: []
skills: [pr, commit]
severity: must
status: active
since: 2026-12-06
decision:
check:
overrides:
reason:
superseded_by:
supersedes:
exceptions:
history:
  - 2026-12-06 · active · kit 0.16.0
---

Name a new branch after the work it carries: `<type>/<scope>-<task>`. Type: `feat` (screens, flows, features), `fix` (bug fix), `ds` (DS profile, bringing a DS version into apps), `docs` (spec, handoff, documentation), `rules` (rules, skills, kit), `tool` (scripts, build, workflows). Scope: an app id from `kit.config.json > apps`, or `ds`, `repo`. Task: 2 to 6 lowercase words without diacritics, joined by hyphens, in the project language; a work item number goes first (`pbi1234-`). At most 60 characters; add `-2` if the name is taken. Example: `feat/acme-web-pbi1234-scheduled-tasks`. A session that was given a generated branch name proposes a name in this pattern once the work is clear, before the first push, and asks the user; if the user agrees, rename the branch, then push it under the new name; if not, keep the given branch and put the work in the pull request title. Never rename a branch that is pushed or has a pull request. One branch, one piece of work.

Why: a branch list, a pull request list and a merge history are read by people who did not do the work; a generated or vague name tells them nothing.
