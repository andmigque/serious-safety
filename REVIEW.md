# Reviewing Serious Safety changes

## 1. Commit messages

For new commits, write a short subject that starts with an action verb and names the change. A clear subject can stand alone, as in this documentation example.

```text
Explain how to open a HazCom illustration with Enter
```

Add a body after a blank line when the reason, safety implications or compatibility tradeoff would be unclear from the subject. Describe the effect on the user. You can include `Refs #<number>` for context.

```text
Keep unconfirmed expiration dates out of the renewal calculation

An estimated expiration could give the laboratory a misleading filing
window. Keep the reported date in Open items until it is confirmed.

Refs #27
```

This written convention needs no Git template, hook or history rewrite. Put the full list of related issues and any closing keywords in the [pull request description](.github/PULL_REQUEST_TEMPLATE.md), even when a commit mentions the issue.

## 2. Pull request evidence

Use local verification for each change. Record the scope, commands, results and any skipped checks with reasons under **1. Summary**. Include the behavior you observed for a user-facing change. Keep unresolved review comments visible there with links to the discussions and the remaining decisions. Update the evidence after changes that affect the results. Use **2. Related issues** for issue links or write “No related issue.”

### 2.1 Checks by change

Review the diff against the target branch. Run `git diff --check origin/main...HEAD`, replacing `origin/main` if the pull request targets another branch. Use `git ls-files` to distinguish tracked source from local environments, build outputs and generated drafts. Apply each relevant row for a mixed change.

| Change | Minimum evidence |
|---|---|
| Skill code, data, templates or behavior in `SKILL.md` | Run the [locked checks](README.md#verify-a-change) in each affected project. Report test counts, lockfile and wheel results. Exercise the changed case and a failure or boundary case. For a safety decision, compare the result with the cited source. |
| Registration, packaging or launcher | Run the root checks and each affected skill’s checks. Verify the command in `safety list`, inspect the wheel’s entry point and resources, and run a real query or interview outside the checkout in the supported installation mode. |
| Documentation only | Check changed links, headings, citations and examples against the named version. Try any changed commands. State why runtime tests do not apply if the edit changes no behavior. |
| Scaffold | Compare tracked paths with the skill plan. Check the name and description in `SKILL.md`, console registration and available schemas. Run `uv lock --check` and `uv build --wheel` in the skill directory. Inspect the archive and verify that the launcher leaves unfinished commands unavailable. List the placeholders and deferred checks. |

For changed menus or questionnaires, validate the bundled data against the schema and show that a malformed example fails.

When running Exemplar Python, check a clean export of tracked files without `build/`, `dist/` or local environments. Record the test revision and any failures. For changes to the HazCom and inspection viewers, check the [subprocess finding](https://github.com/andmigque/serious-safety/issues/32) on the revision under review and exercise selection, cancellation and a missing viewer.

### 2.2 Safety regressions

The locked suites cover these decisions. When changing one, identify the relevant case and its result in the summary. Add a regression test for any newly discovered failure.

| Suite | Outcome to verify |
|---|---|
| [Emergency Action Plan](skills/emergency-action-plan/tests/test_eap.py) | [#22](https://github.com/andmigque/serious-safety/issues/22) Immediate evacuation conflicts with firefighting or shutdown assignments. Resolve the conflict before saving. |
| [Surface Inspection Plan](skills/surface-inspection-plan/tests/test_sip.py) | [#23](https://github.com/andmigque/serious-safety/issues/23) Check fixed-ladder platform dimensions independently of cages. [#24](https://github.com/andmigque/serious-safety/issues/24) A deep pit needs the applicable protection checks. [#25](https://github.com/andmigque/serious-safety/issues/25) Unknown equipment and conflicting protection remain visible. |
| [Standard](skills/standard/tests/test_standard.py) | [#26](https://github.com/andmigque/serious-safety/issues/26) Pending agency evidence leaves the standards comparison open. |
| [Lab Testing](skills/lab-testing/tests/test_lab_testing.py) | [#27](https://github.com/andmigque/serious-safety/issues/27) Missing evidence stays open. An unconfirmed expiration yields no renewal window. |

### 2.3 Review and automation

The author supplies the evidence and the maintainer reviews the diff, results and open questions before merging. This process uses the existing local checks and does not require a GitHub Actions run or a formal approval count. Any proposal to make a check or approval mandatory on GitHub needs a separate maintainer decision about scope, exceptions and what happens when a check cannot run.
