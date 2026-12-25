# fdbase/.github

Organization-wide GitHub community health files, CI/CD engineering standard, and reusable GitHub Actions workflows for the [`fdbase`](https://github.com/fdbase) organization.

## Contents

- [CI_CD_STANDARD.md](CI_CD_STANDARD.md) — Organization-wide CI/CD baseline (DECISIONS #23, Chinese + English) with quick-start copy-paste templates.
- [profile/README.md](profile/README.md) — Public organization profile rendered on `https://github.com/fdbase`.
- [.github/workflows/reusable-hygiene.yml](.github/workflows/reusable-hygiene.yml) — Reusable zero-secret, zero-local-path, YAML, SHA-pin, and cloud-runner hygiene gate.
- [.github/workflows/reusable-go-ci.yml](.github/workflows/reusable-go-ci.yml) — Reusable Go fast-PR / full-`-race` CI workflow with unified Go cache.
- [.github/workflows/reusable-pnpm-ci.yml](.github/workflows/reusable-pnpm-ci.yml) — Reusable Node 22 + pnpm 12 CI workflow (`--prefer-offline`, parallel check/test + build).
- [.github/workflows/ci.yml](.github/workflows/ci.yml) — Self-check workflow verifying this repository and all reusable workflows.
