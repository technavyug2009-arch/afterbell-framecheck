# Contributing

This is a release-preparation draft. The goal is a small, reliable, local QA tool that real creators and developers can use.

Before sending a change:
- Describe the specific defect, reproduction steps, expected behavior, and test result.
- Prefer synthetic fixtures or media you have the right to share.
- Never submit credentials, personal media, confidential footage, or proprietary third-party assets.
- Run `python3 -m unittest discover -s tests -v`.
- Preserve the read-only default and documented CLI/JSON behavior.
- Distinguish measured signals from interpretation. Flagging a freeze does not prove it is unintentional.

Maintainers should triage reproducible reports, review changes, and record fixes in CHANGELOG.md. A license must be approved before accepting external contributions to a public repository.
