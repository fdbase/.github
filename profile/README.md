<div align="center">

<a href="https://fdbase.com">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/fdbase/fdbase/main/brand/fdbase-wordmark-en-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/fdbase/fdbase/main/brand/fdbase-wordmark-en-light.svg">
    <img alt="FDBase" src="https://raw.githubusercontent.com/fdbase/fdbase/main/brand/fdbase-wordmark-en-light.svg" height="56">
  </picture>
</a>

### Open Enterprise Ontology · Ultra-Thin Zero-Trust Security Microkernel · Turnkey Fit-Out (`.fdbpkg`)

<p>
  <a href="https://fdbase.com"><strong>Website</strong></a> &middot;
  <a href="https://box.fdbase.com"><strong>Live Demo</strong></a> &middot;
  <a href="https://learn.fdbase.com"><strong>Learn</strong></a> &middot;
  <a href="https://x.com/realchendahuang"><strong>X (@realchendahuang)</strong></a> &middot;
  <a href="https://github.com/fdbase/fdbase/discussions"><strong>Discussions</strong></a>
</p>

<br />

<a href="https://box.fdbase.com">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://fdbase.com/screenshots/hub-ai-dark.webp">
    <source media="(prefers-color-scheme: light)" srcset="https://fdbase.com/screenshots/hub-ai-light.webp">
    <img alt="FDBase — Open Enterprise Ontology, Studio & Governed AI Action Foundation" src="https://fdbase.com/screenshots/hub-ai-light.webp" width="100%">
  </picture>
</a>

</div>

---

**FDBase** is a self-hosted, open-source Enterprise Data & Action Foundation built by **Ningbo Xinghe Chuangzhi Technology Co., Ltd. (宁波星核创智科技有限公司)** for Forward Deployed Engineering (FDE) teams and governed AI operations.

- **Minimal Sovereign Stack**: Runs on a **single static Go binary + PostgreSQL 17 + standard S3** in **512 MB RAM** — zero proprietary databases, zero cluster bloat, zero vendor lock-in, free for single-organization self-hosting (with pure Apache-2.0 SDKs & extensions; see [docs/COMMERCIAL_LICENSE.md](https://github.com/fdbase/.github/blob/main/docs/COMMERCIAL_LICENSE.md) for commercial white-labeling and multi-tenant SaaS on `FDBase Open Source License` repositories).
- **One Declarative Ontology, Five Surfaces**: Define `ObjectType`, `LinkType`, `Interface`, dynamic OSP/PSP security policies, and Kinetic `ActionType` once in `ontology.yaml` to power REST APIs, Streamable HTTP MCP tools for AI agents, zero-dependency typed OSDKs (TypeScript / Python / Go), declarative operational views, and sandboxed `fdbase eval` regression suites.
- **Unbypassable L1 Zero-Trust Security Microkernel**: Auth/RBAC/OIDC (`Principal.Attrs` ABAC), row-level OSP filters, field-level PSP masking, Dual-UID process isolation (`10001`/`10002`), SSRF egress firewall, Vault secret custody, persistent HITL approval gates, immutable Audit Ledger, and Ed25519-signed updates.
- **Zero-Fork Turnkey Fit-Out (`.fdbpkg`)**: Ship vertical industry solutions as cryptographically signed bundles with an isolated L5 Tenant Overlay — upgradeable and rollback-safe without ever forking the core server.

## Quick Start

Launch FDBase locally via Docker Compose in one minute:

```bash
git clone https://github.com/fdbase/fdbase.git && cd fdbase
cp .env.example .env
make docker-up
```

Open **`http://localhost:8080`** to explore the Zero-API-Key `/setup` interactive sandbox, or try the hosted **[Live Demo (`box.fdbase.com`)](https://box.fdbase.com)** right away.

> If FDBase helps your team, star **[`fdbase/fdbase`](https://github.com/fdbase/fdbase)** on GitHub and follow **[@realchendahuang](https://x.com/realchendahuang)** on X for release notes and engineering updates.

## Repository Architecture

| Repository | Role |
| :--- | :--- |
| [`fdbase/fdbase`](https://github.com/fdbase/fdbase) | Core single-binary Go server, Web OS, Studio, CLI, Ontology & Connector engines, and typed OSDKs |
| [`fdbase/desktop`](https://github.com/fdbase/desktop) | Cross-platform desktop app (Electron thin shell + Rust edge local compute daemon) |
| [`fdbase/ios`](https://github.com/fdbase/ios) | Pure-native iOS client (Swift 6 + SwiftUI) with native 14+9 L1 Tone IR |
| [`fdbase/android`](https://github.com/fdbase/android) | Pure-native Android client (Kotlin 2 + Jetpack Compose) with native 14+9 L1 Tone IR |
| [`fdbase/workspace-suite`](https://github.com/fdbase/workspace-suite) | Official pure Apache-2.0 workspace collaboration sidecar suite (`calendar`, `projects`, `hub-chat`, `meetings`) |
| [`fdbase/open-office-kit`](https://github.com/fdbase/open-office-kit) | Host-agnostic pure Apache-2.0 foundation for `fdb.docir/v2`, Block-Anchored Markdown, OOXML conversion, and Suite SDK |
| [`fdbase/plugins`](https://github.com/fdbase/plugins) | Official cloud code plugins (IM channels, channel bundles, and enterprise KB connectors) |
| [`fdbase/templates`](https://github.com/fdbase/templates) | Official zero-code industry fit-out templates and Tone UI themes |
| [`fdbase/registry`](https://github.com/fdbase/registry) | Ed25519-signed extension, template, and theme registry index |
| [`fdbase/site`](https://github.com/fdbase/site) | Official website (`fdbase.com`) and release / registry edge gateway |

## Links & Community

- **Website & Directory**: [fdbase.com](https://fdbase.com)
- **Live Demo**: [box.fdbase.com](https://box.fdbase.com)
- **FDE Courses & Guides**: [learn.fdbase.com](https://learn.fdbase.com)
- **Community Discussions**: [github.com/fdbase/fdbase/discussions](https://github.com/fdbase/fdbase/discussions)
- **Follow on X**: [@realchendahuang](https://x.com/realchendahuang)
- **General Contact**: [hello@fdbase.com](mailto:hello@fdbase.com)
- **Security Reporting**: [SECURITY.md](https://github.com/fdbase/.github/blob/main/SECURITY.md) · [security@fdbase.com](mailto:security@fdbase.com)
- **Engineering & Governance**: [CI/CD Standard (`CI_CD_STANDARD.md`)](https://github.com/fdbase/.github/blob/main/CI_CD_STANDARD.md) · [CONTRIBUTING.md](https://github.com/fdbase/.github/blob/main/CONTRIBUTING.md) · [SUPPORT.md](https://github.com/fdbase/.github/blob/main/SUPPORT.md) · [CODE_OF_CONDUCT.md](https://github.com/fdbase/.github/blob/main/CODE_OF_CONDUCT.md)
