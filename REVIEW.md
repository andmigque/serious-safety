# Reviewing Serious Safety changes

## 1. Commit messages

For new commits, write a short subject that starts with an action verb and names the change. A subject alone is enough when it explains the change. For example, a documentation edit could use this subject.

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

This written convention needs no Git template, hook or history rewrite. Put closing keywords and the full list of related issues in the [pull request template](.github/PULL_REQUEST_TEMPLATE.md), even when a commit mentions the issue.
