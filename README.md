# fdbase/.github

[![CI](https://github.com/fdbase/.github/actions/workflows/ci.yml/badge.svg)](https://github.com/fdbase/.github/actions/workflows/ci.yml)
[![Org Health Sentinel](https://github.com/fdbase/.github/actions/workflows/health-sentinel.yml/badge.svg)](https://github.com/fdbase/.github/actions/workflows/health-sentinel.yml)

Organization-wide GitHub community health files, **AI-Native Trunk-Based Fast Iteration** CI/CD engineering standard, and reusable GitHub Actions workflows for the [`fdbase`](https://github.com/fdbase) organization.

## AI-Native Trunk-Based Fast Iteration Standard

All repositories under `github.com/fdbase` follow the org-wide standard codified in [CI_CD_STANDARD.md](CI_CD_STANDARD.md) while keeping 40-char SHA pinning, least-privilege `permissions`, zero-credential hygiene, and signed public releases non-negotiable:

- **Single-track changes (<3m)**: run `make fast` locally (~10–20s deterministic gate) and push directly to `main` (zero routine Issue/PR/CI-wait overhead).
- **Parallel multi-track or large (>3m) work**: isolate in a Git worktree, merge locally back to `main`, verify with `make fast`, push directly, and remove the worktree.
- **Async remote CI safety net**: GitHub Actions runs asynchronously post-push (fix-forward on `main` within 2m if red; only public release tags and external contributor PRs wait on cloud CI). Every workflow enforces `cancel-in-progress: ${{ github.event_name == 'pull_request' }}` (never self-cancels `main`) and `ci-gate` `if: ${{ !cancelled() }}` (zero cancelled false-reds).
- **Releases**: local fast releases (`make release-local` / direct deploy) for daily iteration; cloud `release.yml` runs asynchronously for public milestones and multi-OS signed desktop installers.
- **Standard repo artifacts**: every repo maintains a concise `AGENTS.md`, a `<=80`-line `CODEBASE_MAP.md`, and `make fast` (`scripts/fast-check.sh`).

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

- [docs/COMMERCIAL_LICENSE.md](docs/COMMERCIAL_LICENSE.md) — Commercial licensing guide strictly scoped to core and official client components declaring `FDBase Open Source License` (`fdbase/fdbase`: `server/` and `apps/{web,desktop,ios,android}/`). Stored under `docs/` rather than repository root so GitHub Default Community Health Files never auto-project commercial terms onto pure **Apache-2.0** ecosystem assets (`fdbase/.github`, plus `plugins/` and SDK subdirectories inside `fdbase/fdbase`).

## Reusable Workflows Matrix

All 7 organization-wide reusable workflows can be called directly via `uses: fdbase/.github/.github/workflows/<file>@main` (or pinned to a 40-char commit SHA):

| Workflow | Role | Primary Inputs / Outputs |
| :--- | :--- | :--- |
| [.github/workflows/reusable-hygiene.yml](.github/workflows/reusable-hygiene.yml) | Zero-secret, zero-local-path, JSON/YAML, 40-char SHA-pin, cloud-runner, workflow security (`pwn-request` / script-injection / `write-all` / `timeout-minutes`), and optional Rust `fdbase-conformance` gate | `check-yaml`, `check-json`, `check-sha-pins`, `check-secrets`, `check-local-paths`, `forbid-self-hosted`, `check-workflow-security`, `conformance-manifests`, `core-ref`, `timeout-minutes` |
| [.github/workflows/reusable-conformance.yml](.github/workflows/reusable-conformance.yml) | Standalone authoritative Rust `fdbase-conformance` (`manifest`, `ontology`, `fitout`, `openapi`) gate with Cargo workspace tree-hash binary cache | `manifest-glob`, `ontology-glob`, `fitout-glob`, `openapi-glob`, `check-ontology`, `exclude-regex`, `require-match`, `core-ref`, `timeout-minutes` |
| [.github/workflows/reusable-go-ci.yml](.github/workflows/reusable-go-ci.yml) | Go fast-PR / full-`-race` CI with lockfile-keyed Go cache, `CGO_ENABLED=0`-safe `race` control, and optional Rust `fdbase-conformance` check | `working-directory`, `mode`, `go-version`, `race`, `test-packages`, `run-vet`, `cgo-enabled`, `conformance-manifests`, `timeout-minutes` |
| [.github/workflows/reusable-pnpm-ci.yml](.github/workflows/reusable-pnpm-ci.yml) | Node 22 + pnpm 12 CI (`packageManager`-aware, `--prefer-offline`, zero-lockfile compatible, parallel check/test + build) and optional Rust `fdbase-conformance` check | `working-directory`, `node-version`, `pnpm-version`, `check-command`, `test-command`, `build-command`, `conformance-manifests`, `timeout-minutes` |
| [.github/workflows/reusable-rust-ci.yml](.github/workflows/reusable-rust-ci.yml) | Rust fast-PR (`fmt`/`clippy`/`test`) & full-`main` (`--release`) CI with `Swatinem/rust-cache` and optional Rust `fdbase-conformance` manifest check | `working-directory`, `mode`, `run-fmt`, `run-clippy`, `test-args`, `extra-command`, `conformance-manifests`, `core-ref`, `timeout-minutes` |
| [.github/workflows/reusable-python-ci.yml](.github/workflows/reusable-python-ci.yml) | 3-line Python CI with pip/uv caching, configurable lint & test commands, and deterministic `timeout-minutes` | `working-directory`, `python-version`, `install-command`, `lint-command`, `test-command`, `cache`, `timeout-minutes` |
| [.github/workflows/reusable-fitout-ci.yml](.github/workflows/reusable-fitout-ci.yml) | Layer 4 commercial Fit-Out CI & Release pipeline (`fdbase/fitouts` monorepo + single-pack repos, Rust `fdbase-conformance` + `fdbase-updater`, double-pack tamper check, signed `.fdbpkg`) | Inputs: `fitout_slug`, `bundle_dir`, `core_ref`, `run_eval`, `pack_release`, `publish_release` · Outputs: `slug`, `version` |

## Org Profile, CI/CD Standard & Automation Scripts

- [CI_CD_STANDARD.md](CI_CD_STANDARD.md) — Organization-wide AI-Native Trunk-Based CI/CD baseline (DECISIONS #23, Chinese + English) with quick-start copy-paste templates, repo artifact contracts, and approved 40-char Action SHAs.
- [Makefile](Makefile) & [scripts/fast-check.sh](scripts/fast-check.sh) — Local `make fast` / `make check` (`--all`) bash 3.2-compatible gate validating zero-secret hygiene, workflow YAML syntax, pattern/SHA sync, and unit/contract tests in seconds.
- [profile/README.md](profile/README.md) — Public organization profile rendered on `https://github.com/fdbase` (with vendored light/dark brand wordmarks under `profile/assets/`).
- [.github/CODEOWNERS](.github/CODEOWNERS) & [.github/dependabot.yml](.github/dependabot.yml) — Ownership and automated weekly GitHub Actions SHA update automation.
- [scripts/sync_workflows.py](scripts/sync_workflows.py) — Single-source-of-truth parity enforcement (`--check` in CI / `--apply` locally) keeping embedded workflow scripts synchronized with canonical `scripts/` modules with zero drift.
- [scripts/org_hygiene.py](scripts/org_hygiene.py) — Canonical local-CLI and CI hygiene engine enforcing zero-secret, zero-local-path, JSON/YAML validity, 40-char Action SHA pinning, cloud-only runners, and workflow security gates including `pwn-request` (`pull_request_target` unsafe PR-head checkout) detection.
- [.github/workflows/health-sentinel.yml](.github/workflows/health-sentinel.yml) & [scripts/org_health_audit.py](scripts/org_health_audit.py) — Weekly scheduled & on-demand sentinel with auto-extracted doc URL verification, live external asset/hero/Atom checks, license boundary verification, and a live org-wide CI status dashboard in `GITHUB_STEP_SUMMARY`.
- [.github/workflows/ci.yml](.github/workflows/ci.yml) & [tests/test_workflows.py](tests/test_workflows.py) — Deterministic self-check suite running SHA-256-verified `actionlint` v1.7.12, ShellCheck, workflow hardening/SHA-parity/rule-parity gates, live fixture tests of hygiene & Fit-Out metadata scripts, license root isolation, `FUNDING.yml`, issue templates, and profile HTML asset verification.
