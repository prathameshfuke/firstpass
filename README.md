# firstpass

First-pass GitHub issue triage using TypeSafe's [Jev](https://docs.typesafe.ai/introduction) model.

When an issue is opened it:

- labels it `bug`, `enhancement` or `question`
- gives bugs a `severity: low/medium/high` label
- asks for reproduction steps when a bug has none
- flags a possible duplicate (titles of the 100 newest open issues and PRs)
- adds `needs-triage` instead when unsure of the type

It never closes or edits issues: issue text is untrusted and can sway the model.

## Setup

1. Copy `firstpass.py` and `.github/workflows/firstpass.yml` into your repo.
2. Add an Actions secret named `TYPESAFE_API_KEY`.

## Dry run

Prints what it would do, changes nothing:

```bash
GITHUB_REPOSITORY=owner/name GITHUB_TOKEN=... TYPESAFE_API_KEY=... python3 firstpass.py 42
```

## Test

```bash
python3 test_firstpass.py
```

Status: tested with made-up model answers only. Thresholds at the top of `firstpass.py` are untuned.
