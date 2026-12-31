# Security Policy

FDBase takes the security of our zero-trust microkernel, clients, supply chain, and extension ecosystem seriously. This policy applies across all repositories under [`github.com/fdbase`](https://github.com/fdbase) unless a repository defines a more specific `SECURITY.md`.

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub Issues, Pull Requests, or Discussions.**

1. **Preferred — GitHub Private Vulnerability Reporting**: Open the **Security** tab of the affected repository and select **Advisories → Report a vulnerability** (for core server/protocol issues, go directly to [`fdbase/fdbase` Security Advisories](https://github.com/fdbase/fdbase/security/advisories/new)).
2. **Direct Private Email**: Send your report directly to **[`security@fdbase.com`](mailto:security@fdbase.com)** — use this if Private Vulnerability Reporting is unavailable on a specific repository, for cross-repository issues, or for private escalation.

For general non-security inquiries, contact [`hello@fdbase.com`](mailto:hello@fdbase.com) or reach out via [Support](https://github.com/fdbase/.github/blob/main/SUPPORT.md). Never disclose unpatched vulnerabilities on public issues, discussions, or X ([`@realchendahuang`](https://x.com/realchendahuang)).

### What to Include

- Affected repository, component, and version / commit SHA
- Clear reproduction steps or a minimal proof of concept (PoC)
- Security impact and affected trust boundary
- Suggested fix or mitigation (optional)

## Supported Versions

Security fixes are maintained for the **latest minor release** and the **`main`** branch of each active repository:

| Component (`fdbase/fdbase` 6-in-1 Monorepo) | Supported |
| :--- | :--- |
| [`fdbase/fdbase`](https://github.com/fdbase/fdbase) — `server/` & `apps/web/` (Rust microkernel `fdbased`, CLI, updater, conformance & Web OS) | Latest release & `main` |
| [`fdbase/fdbase`](https://github.com/fdbase/fdbase) — `plugins/` (Official Wire v2 Rust plugins, `fdbase-plugin-sdk`, `templates/`, `themes/`, `registry/`) | Latest release & `main` |
| [`fdbase/fdbase`](https://github.com/fdbase/fdbase) — `apps/desktop/` (Electron thin shell & Rust `edge-core` daemon) | Latest release & `main` |
| [`fdbase/fdbase`](https://github.com/fdbase/fdbase) — `apps/ios/` (Swift 6 / SwiftUI) & `apps/android/` (Kotlin 2 / Jetpack Compose) | Latest release & `main` |
| [`fdbase/fdbase`](https://github.com/fdbase/fdbase) — `site/` (Official website & signed release / registry edge gateway) | Latest release & `main` |

Published advisories and yanked-release notices are distributed via GitHub Security Advisories and the official security Atom feed at [`https://fdbase.com/releases/security-atom.xml`](https://fdbase.com/releases/security-atom.xml).

## Security Scope

Reports targeting the following FDBase security boundaries are especially high priority:

- **L1 Zero-Trust Security Microkernel**: Auth / RBAC / OIDC (`Principal.Attrs` ABAC), Space ACL, OSP row-level filters, PSP field masking, HITL approval gate bypasses, and Audit Ledger tampering.
- **Process, Filesystem & Network Isolation**: Dual-UID container/process boundaries (UID `10001` `fdbased` / UID `10002` `fdbase-agent`), `cap_drop: [ALL]`, VFS path traversal / symlink escape (`os.Root`), and SSRF egress firewall (`netsec`).
- **Secret Custody & Vault**: `.master.key` (`0600`) custody, Vault secret leakage, LLM Gateway `RunToken` / `local_only` policy bypasses, or unintended secret exposure in logs/exports.
- **Cryptographic Supply Chain & Verification**: Dual-layer **Ed25519** signature verification, anti-rollback (`seq`) and anti-freeze (`expires_at`) enforcement across `.fdbpkg` fit-out bundles, `plugins/registry/` manifests, and `fdbase-updater` updates.
- **Clients & Extensions**: Electron thin-shell preload / same-origin / `fdb://` deep-link validation (`apps/desktop/`), native client credential storage (`apps/ios/`, `apps/android/`), and official plugin / sidecar isolation (`plugins/`).

## Response Timeline & Disclosure

- **Acknowledgment**: within **48 hours** (2 business days).
- **Triage & Assessment**: within **5 business days**, confirming scope, severity, and remediation plan.
- **Fix & Coordinated Disclosure**: target remediation within **14 days** for Critical/High issues and **30 days** for Medium/Low issues. Once a fix is released, we publish a GitHub Security Advisory (and CVE when applicable) and credit the reporter unless anonymity is requested.

## Safe Harbor

We support good-faith security research. Please test only against instances you own or control, avoid accessing or modifying third-party data, and give maintainers reasonable time to remediate before public disclosure.
