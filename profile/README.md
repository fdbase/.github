<div align="center">

<a href="https://fdbase.com">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/fdbase-wordmark-en-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/fdbase-wordmark-en-light.svg">
    <img alt="FDBase" src="./assets/fdbase-wordmark-en-light.svg" height="56">
  </picture>
</a>

### Pure-Rust Enterprise Ontology · Ultra-Thin Zero-Trust Microkernel · 15 Core Plugins · Turnkey Fit-Out (`.fdbpkg`)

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
    <img alt="FDBase — Pure-Rust Open Enterprise Ontology, Obsidian-Style Core Plugins & Governed AI Action Foundation" src="https://fdbase.com/screenshots/hub-ai-light.webp" width="100%">
  </picture>
</a>

</div>

---

**FDBase** is a self-hosted, open-source Enterprise Data & Action Foundation built by **Ningbo Xinghe Chuangzhi Technology Co., Ltd. (宁波星核创智科技有限公司)** for Forward Deployed Engineering (FDE) teams and governed AI operations.

- **Pure-Rust Sovereign Microkernel (`fdbased`)**: Ships as a **single native Rust binary + PostgreSQL 17 + standard S3** in **512 MB RAM** — zero GC pauses, zero proprietary databases, zero cluster bloat, free for single-organization self-hosting (with pure Apache-2.0 SDKs & plugins; see [docs/COMMERCIAL_LICENSE.md](https://github.com/fdbase/.github/blob/main/docs/COMMERCIAL_LICENSE.md) for commercial white-labeling and multi-tenant SaaS on `FDBase Open Source License` repositories).
- **15 Obsidian-Style Toggleable Core Plugins**: Built-in, zero-iframe native modules (`core.chat`, `core.kb`, `core.tables`, `core.calendar`, `core.meetings`, `core.projects`, `core.collab`, `core.refinery`, `core.rag`, `core.gitkb`, `core.workflows`, `core.ontology`, `core.connectors`, `core.channels`, `core.devstudio`) that can be enabled per workspace without bloating the L1 microkernel.
- **Unbypassable L1 Zero-Trust Security Microkernel**: Auth/RBAC/OIDC (`Principal.Attrs` ABAC), row-level OSP filters, field-level PSP masking, Wasmtime / Wire v2 JSON-RPC 2.0 / MCP plugin sandboxes, SSRF egress firewall, Vault secret custody, persistent HITL approval gates, immutable Audit Ledger, and Ed25519-signed atomic updates (`fdbase-updater`).
- **Zero-Fork Turnkey Fit-Out (`.fdbpkg`)**: Ship vertical industry solutions as deterministic, Ed25519-signed declarative bundles with an RFC 7396 L5 Tenant Overlay — upgradeable and rollback-safe without ever forking the core server.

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

| Repository | Stack & Scope | Role |
| :--- | :--- | :--- |
| [`fdbase/fdbase`](https://github.com/fdbase/fdbase) | **Unified 6-in-1 Monorepo** (Pure Rust Edition 2024 + React/TS + Electron + Swift 6 + Kotlin 2 + Astro) | Single source of truth for the FDBase platform (`v1.0.0`): `server/`, `plugins/`, `apps/{web,desktop,ios,android}/`, and `site/` |
| `fdbase/fitouts` *(Private Commercial)* | Declarative L4 `.fdbpkg` | **4 commercial turnkey Fit-Outs** (`fitout-foreign-trade`, `fitout-law-firm`, `fitout-interior-renovation`, `fitout-oem-manufacturing`) with OSP/PSP security evals, RFC 7396 L5 overlays, and Ed25519-signed `.fdbpkg` delivery (see [Commercial License](https://github.com/fdbase/.github/blob/main/docs/COMMERCIAL_LICENSE.md)) |
| [`fdbase/.github`](https://github.com/fdbase/.github) | GitHub Actions (`Apache-2.0`) | Organization governance, AI-Native Trunk-Based CI/CD standard, and reusable Rust conformance & Fit-Out workflows |

### Inside [`fdbase/fdbase`](https://github.com/fdbase/fdbase) (6-in-1 Monorepo)

| Path | Stack & License | Scope |
| :--- | :--- | :--- |
| `server/` | Pure Rust (Edition 2024) | Thin L1 zero-trust microkernel (`fdbased`), **15 Obsidian-style Core Plugins** (`core.chat`, `core.kb`, `core.tables`, `core.calendar`, `core.meetings`, `core.projects`, `core.collab`, `core.refinery`, `core.rag`, `core.gitkb`, `core.workflows`, `core.ontology`, `core.connectors`, `core.channels`, `core.devstudio`), `fdbase-cli`, `fdbase-updater`, and `fdbase-conformance` |
| `plugins/` | Pure Rust (`Apache-2.0`) | Official Wire v2 JSON-RPC 2.0 plugin SDK (`fdbase-plugin-sdk`), **7 curated pure-Rust plugins** (`channel-feishu`, `channel-wecom`, `channel-email`, `ext-conn-feishu`, `ext-office-refinery`, `ext-matrix-extractor`, `ext-webhook-ingest`), declarative `templates/` & `themes/`, and TUF-Lite signed `registry/` |
| `apps/web/` | React + TypeScript | Web OS console (compiled & embedded into the single `fdbased` binary) |
| `apps/desktop/` | Electron + Rust `edge-core` | Cross-platform desktop app (thin Electron shell + Rust local compute daemon) |
| `apps/ios/` | Swift 6 + SwiftUI | Pure-native iOS client with native Tone IR |
| `apps/android/` | Kotlin 2 + Jetpack Compose | Pure-native Android client with native Tone IR |
| `site/` | Astro + Cloudflare R2 | Official website (`fdbase.com`) and signed release / registry edge gateway |

## Links & Community

- **Website & Directory**: [fdbase.com](https://fdbase.com)
- **Live Demo**: [box.fdbase.com](https://box.fdbase.com)
- **FDE Courses & Guides**: [learn.fdbase.com](https://learn.fdbase.com)
- **Community Discussions**: [github.com/fdbase/fdbase/discussions](https://github.com/fdbase/fdbase/discussions)
- **Follow on X**: [@realchendahuang](https://x.com/realchendahuang)
- **General Contact**: [hello@fdbase.com](mailto:hello@fdbase.com)
- **Security Reporting**: [SECURITY.md](https://github.com/fdbase/.github/blob/main/SECURITY.md) · [security@fdbase.com](mailto:security@fdbase.com)
- **Engineering & Governance**: [CI/CD Standard (`CI_CD_STANDARD.md`)](https://github.com/fdbase/.github/blob/main/CI_CD_STANDARD.md) · [CONTRIBUTING.md](https://github.com/fdbase/.github/blob/main/CONTRIBUTING.md) · [SUPPORT.md](https://github.com/fdbase/.github/blob/main/SUPPORT.md) · [CODE_OF_CONDUCT.md](https://github.com/fdbase/.github/blob/main/CODE_OF_CONDUCT.md)
