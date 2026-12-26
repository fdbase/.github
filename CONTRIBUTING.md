# Contributing to FDBase

Thank you for contributing to [`github.com/fdbase`](https://github.com/fdbase)! This guide defines the default contributor workflow across all FDBase repositories unless a repository provides a repo-specific `CONTRIBUTING.md`.

## License & Contributor Terms

FDBase repositories follow a clear tiered licensing model owned by **Ningbo Xinghe Chuangzhi Technology Co., Ltd. (宁波星核创智科技有限公司)**:

- **Core & Clients (`fdbase/fdbase`, `fdbase/desktop`, `fdbase/ios`, `fdbase/android`)**: **[FDBase Open Source License](https://github.com/fdbase/fdbase/blob/main/LICENSE)** (Apache License 2.0 with Additional Conditions — free for personal use, single-organization internal deployment, and single-client delivery with official branding preserved; commercial white-labeling, multi-tenant SaaS hosting, and OEM/competitive repackaging require a [Commercial License](https://github.com/fdbase/.github/blob/main/docs/COMMERCIAL_LICENSE.md)).
- **Ecosystem SDKs, Office Engine Kit, Workspace Suite, Plugins, Templates & Registry (`server/pkg/extsdk`, `sdk/*`, `fdbase/open-office-kit`, `fdbase/workspace-suite`, `fdbase/plugins`, `fdbase/templates`, `fdbase/registry`)**: pure **Apache License 2.0** (governed strictly by standard Apache-2.0 with zero commercial additional conditions).
- **Website, Brand Assets & Commercial Fit-Out Showrooms (`fdbase/site`, private `fdbase/fitout-*`)**: **All Rights Reserved / Proprietary**.

By submitting a Pull Request or Contribution to any FDBase repository, you agree to the repository's `LICENSE` (including its Contributor Terms) and [TRADEMARK.md](TRADEMARK.md).

## Before You Start

1. **Issue-First for Non-Trivial Changes**:
   - Have an open design idea, usage question, or FDE architecture topic? Start in [GitHub Discussions](https://github.com/fdbase/fdbase/discussions).
   - Found a bug or ready to implement a scoped feature? Open an Issue in the target repository first (typos and small documentation fixes can go straight to a PR).
2. **Read Local Repo Guardrails**: Check the target repository's `README.md`, `AGENTS.md`, and `docs/DECISIONS.md` (if present) before editing so your changes respect existing architectural boundaries.

## Engineering & CI/CD Standards (DECISIONS #23)

FDBase operates a **fast, deterministic, 100% GitHub-hosted CI/CD baseline** — see [`CI_CD_STANDARD.md`](https://github.com/fdbase/.github/blob/main/CI_CD_STANDARD.md) for the full specification:

- **Deterministic Gates Only**: Merging relies strictly on deterministic local & CI checks (compilation, unit/conformance tests, OpenAPI/schema sync, AST/SQL/hygiene lints) aggregated under a single required check: **`CI Gate`**. There is **no always-on AI code review bureaucracy** and no self-hosted runner queue.
- **Fast PR Lane vs. Full `main` Lane**: PRs run fast path-filtered deterministic checks (~30–70s); merges to `main` run full `-race`, E2E, and release checks.
- **Run Local Checks Before Opening a PR**: Run the repository's documented check command (e.g., `make check`, `go test ./...`, `pnpm test`, `./gradlew check`, or `swift test`) and ensure all tests pass before requesting review.
- **Security & Hygiene**: Never commit real credentials, private keys, `.env` files, or personal workstation paths. All third-party GitHub Actions in `.github/workflows/` must be pinned to 40-character commit SHAs.

## Pull Request & Commit Guidelines

- **Conventional Commits**: Use clear prefixes such as `feat(scope): ...`, `fix(scope): ...`, `docs(scope): ...`, `refactor(scope): ...`, `test(scope): ...`, or `chore(scope): ...`.
- **Keep PRs Focused**: One clear objective per PR. Include regression tests for bug fixes and unit/conformance tests for new features.
- **Link Issues**: Reference related issues in the PR description (`Refs #123` or `Closes #123`).

## Security & Conduct

- Report security vulnerabilities privately per [`SECURITY.md`](https://github.com/fdbase/.github/blob/main/SECURITY.md).
- All participation is governed by the FDBase [`CODE_OF_CONDUCT.md`](https://github.com/fdbase/.github/blob/main/CODE_OF_CONDUCT.md).
