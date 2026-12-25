# fdbase/.github

Organization-wide GitHub community health files, CI/CD engineering standard, and reusable GitHub Actions workflows for the [`fdbase`](https://github.com/fdbase) organization.

## Organization Community Health Defaults

Automatically inherited by every current and future repository under `github.com/fdbase` unless overridden locally:

- [SECURITY.md](SECURITY.md) — Organization-wide vulnerability reporting policy, supported versions, security scope, and disclosure timeline.
- [CONTRIBUTING.md](CONTRIBUTING.md) — Default contributor guide aligned with DECISIONS #23 & #25 (tiered FDBase licensing, issue-first, deterministic local & CI gates).
- [COMMERCIAL_LICENSE.md](COMMERCIAL_LICENSE.md) — Organization-wide commercial licensing guide (white-labeling, multi-tenant SaaS, OEM/resale, and ecosystem SDK exemptions).
- [TRADEMARK.md](TRADEMARK.md) — Official FDBase trademark policy owned by Ningbo Xinghe Chuangzhi Technology Co., Ltd. (宁波星核创智科技有限公司).
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — Contributor Covenant v2.1 using verified FDBase organization channels.
- [SUPPORT.md](SUPPORT.md) — Quick pointers to documentation (`https://fdbase.com`), GitHub Discussions, and repository issue trackers.
- [FUNDING.yml](FUNDING.yml) — Organization-wide Sponsor / Commercial Support links (`https://fdbase.com` and `COMMERCIAL_LICENSE.md`).
- [.github/ISSUE_TEMPLATE/01-bug.yml](.github/ISSUE_TEMPLATE/01-bug.yml) — Default Bug Report YAML Issue Form.
- [.github/ISSUE_TEMPLATE/02-feature.yml](.github/ISSUE_TEMPLATE/02-feature.yml) — Default Feature Request YAML Issue Form.
- [.github/ISSUE_TEMPLATE/config.yml](.github/ISSUE_TEMPLATE/config.yml) — Issue chooser configuration linking Discussions, Security reporting, and Docs.
- [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md) — Ultra-lean default Pull Request template.

## Org Profile, CI/CD Standard & Reusable Workflows

- [CI_CD_STANDARD.md](CI_CD_STANDARD.md) — Organization-wide CI/CD baseline (DECISIONS #23, Chinese + English) with quick-start copy-paste templates.
- [profile/README.md](profile/README.md) — Public organization profile rendered on `https://github.com/fdbase`.
- [.github/workflows/reusable-hygiene.yml](.github/workflows/reusable-hygiene.yml) — Reusable zero-secret, zero-local-path, YAML, SHA-pin, and cloud-runner hygiene gate.
- [.github/workflows/reusable-go-ci.yml](.github/workflows/reusable-go-ci.yml) — Reusable Go fast-PR / full-`-race` CI workflow with unified Go cache.
- [.github/workflows/reusable-pnpm-ci.yml](.github/workflows/reusable-pnpm-ci.yml) — Reusable Node 22 + pnpm 12 CI workflow (`--prefer-offline`, parallel check/test + build).
- [.github/workflows/reusable-fitout-ci.yml](.github/workflows/reusable-fitout-ci.yml) — Reusable Layer 4 Fit-Out CI & Release workflow for private commercial `fdbase/fitout-*` repositories (All Rights Reserved; hygiene, Gold conformance, ontology eval, deterministic double-pack + tamper rejection, and signed `.fdbpkg` delivery).
- [.github/workflows/ci.yml](.github/workflows/ci.yml) — Self-check workflow verifying this repository, reusable workflows, issue templates, `FUNDING.yml`, and Markdown links.
