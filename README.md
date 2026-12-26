# fdbase/.github

Organization-wide GitHub community health files, CI/CD engineering standard, and reusable GitHub Actions workflows for the [`fdbase`](https://github.com/fdbase) organization.

## Organization Community Health Defaults

Automatically inherited by every current and future repository under `github.com/fdbase` unless overridden locally:

- [SECURITY.md](SECURITY.md) — Organization-wide vulnerability reporting policy, supported versions, security scope, and disclosure timeline.
- [CONTRIBUTING.md](CONTRIBUTING.md) — Default contributor guide aligned with DECISIONS #23 & #25 (tiered FDBase licensing, issue-first, deterministic local & CI gates).
- [TRADEMARK.md](TRADEMARK.md) — Official FDBase trademark policy owned by Ningbo Xinghe Chuangzhi Technology Co., Ltd. (宁波星核创智科技有限公司), aligned with Apache-2.0 Section 6.
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — Contributor Covenant v2.1 using verified FDBase organization channels.
- [SUPPORT.md](SUPPORT.md) — Quick pointers to documentation (`https://fdbase.com`), GitHub Discussions, and repository issue trackers.
- [FUNDING.yml](FUNDING.yml) — Organization-wide Sponsor / Commercial Support links (`https://fdbase.com` and `docs/COMMERCIAL_LICENSE.md`).
- [.github/ISSUE_TEMPLATE/01-bug.yml](.github/ISSUE_TEMPLATE/01-bug.yml) — Default Bug Report YAML Issue Form.
- [.github/ISSUE_TEMPLATE/02-feature.yml](.github/ISSUE_TEMPLATE/02-feature.yml) — Default Feature Request YAML Issue Form.
- [.github/ISSUE_TEMPLATE/config.yml](.github/ISSUE_TEMPLATE/config.yml) — Issue chooser configuration linking Discussions, Security reporting, and Docs.
- [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md) — Ultra-lean default Pull Request template.

## Scoped Licensing Reference (Isolated from Root Projection)

- [docs/COMMERCIAL_LICENSE.md](docs/COMMERCIAL_LICENSE.md) — Commercial licensing guide strictly scoped to repositories declaring `FDBase Open Source License` (`fdbase/fdbase`, `fdbase/desktop`, `fdbase/ios`, `fdbase/android`). Stored under `docs/` rather than repository root so GitHub Default Community Health Files never auto-project commercial terms onto pure **Apache-2.0** ecosystem repositories (`open-office-kit`, `plugins`, `templates`, `registry`).

## Org Profile, CI/CD Standard & Reusable Workflows

- [CI_CD_STANDARD.md](CI_CD_STANDARD.md) — Organization-wide CI/CD baseline (DECISIONS #23, Chinese + English) with quick-start copy-paste templates.
- [profile/README.md](profile/README.md) — Public organization profile rendered on `https://github.com/fdbase`.
- [.github/workflows/reusable-hygiene.yml](.github/workflows/reusable-hygiene.yml) — Reusable zero-secret, zero-local-path, JSON/YAML, SHA-pin, cloud-runner, and optional `fdbase-conformance` hygiene gate.
- [.github/workflows/reusable-go-ci.yml](.github/workflows/reusable-go-ci.yml) — Reusable Go fast-PR / full-`-race` CI workflow with unified Go cache, optional `CGO_ENABLED`, and optional authoritative `fdbase-conformance manifest` check.
- [.github/workflows/reusable-pnpm-ci.yml](.github/workflows/reusable-pnpm-ci.yml) — Reusable Node 22 + pnpm 12 CI workflow (`--prefer-offline`, zero-lockfile compatible, parallel check/test + build, and optional `fdbase-conformance`).
- [.github/workflows/reusable-conformance.yml](.github/workflows/reusable-conformance.yml) — Standalone reusable authoritative `fdbase-conformance` (`manifest` + `ontology`) workflow against `fdbase/fdbase`.
- [.github/workflows/reusable-fitout-ci.yml](.github/workflows/reusable-fitout-ci.yml) — Reusable Layer 4 Fit-Out CI & Release workflow for the private commercial `fdbase/fitouts` monorepo (and single-pack `fitout-*` repos via `bundle_dir`; All Rights Reserved; hygiene, Gold conformance, ontology eval, deterministic double-pack + tamper rejection, and signed `.fdbpkg` delivery).
- [.github/workflows/ci.yml](.github/workflows/ci.yml) — Self-check workflow verifying this repository, license root isolation, reusable workflows, issue templates, `FUNDING.yml`, and Markdown links.
