---
id: PRC-903
title: One open pull request per work item
category: process
layer: kit
applies_to: []
skills: [pr, commit]
severity: must
status: active
since: 2026-12-27
decision:
check:
overrides:
reason:
superseded_by:
supersedes:
exceptions:
history:
  - 2026-12-27 · active · kit 0.31.0
---

A work item (a PBI, or a named task without a code) has at most one open pull request per repository, and every session that works on it pushes to that pull request's branch. Before the first edit: `python3 <kit>/scripts/work.py start <PBI code or task name>`. It checks the branch out at the latest pushed commit; exit 4 means nothing is open, so start from the default branch and open the one pull request at the first push; exit 3 means several match, so ask which one. The pull request title starts with the PBI code (`PBI 1234 · …`), or with the task name when there is no code; when a code arrives later, put it at the front of the title. Run `work.py find` again just before you open a pull request. A small change that belongs to a PBI in progress: ask once whether to fold it into that pull request. If another session pushed meanwhile, fetch and merge, never force-push. If the push to that branch is refused, merge the branch into your own, open the replacement pull request, then close the old one with a link to it. At the end of a round, rewrite "Where it stands" in `<paths.context>/pbi/<code>/pbi.md`, so the next session needs no old conversation.

Why: people run many short sessions on one work item; with a pull request per session nobody can tell which one holds the latest version.
