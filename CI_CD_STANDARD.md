# FDBase Organization CI/CD Standard (AI-Native Trunk-Based · DECISIONS #23)

> **适用范围 / Scope**：[`github.com/fdbase`](https://github.com/fdbase) 组织下统一 6 合 1 Monorepo（`fdbase/fdbase`：`server/`、`plugins/`、`apps/{web,desktop,ios,android}/`、`site/`）、私有商业精装仓 `fdbase/fitouts`、组织治理仓 `fdbase/.github` 及未来新增扩展/工具仓。
>
> **English Summary**: Every repository under `github.com/fdbase` follows our **AI-Native Trunk-Based Fast Iteration Standard** — ultra-fast local deterministic verification (`make fast`, ~10–20s), direct push to `main` for single-track work, Worktree isolation for parallel/large (>3m) work, async post-push GitHub-hosted CI as a safety net (PR-only cancellation, zero cancelled false-reds), local fast releases for daily iteration with cloud `release.yml` for signed public milestones, and non-negotiable 40-char SHA pinning & zero-credential security.

---

## 1. 六条铁律 / Six Non-Negotiable Rules

| # | 规则 / Rule | 说明 / Standard |
| :--- | :--- | :--- |
| **1** | **AI-Native 主干直推 & 并行 Worktree 隔离**<br>AI-Native trunk-based & worktree isolation | **单线改动（< 3 分钟）**：直接在 `main` 原地执行 → 本地运行 `make fast`（~10–20s 确定性预检）→ 直接 commit 并 push `main`（零常规 Issue、零 PR、不傻等云端 CI）。<br>**并行多需求或大型任务（> 3 分钟）**：使用 Git Worktree 隔离执行 → 本地合并回 `main` + 运行 `make fast` 验绿 → 直推 `main` 并回收 worktree。<br>永久下线常驻 AI Review 闸门，所有质量卡点 100% 依赖确定性编译、单测、Schema/OpenAPI/Conformance 与卫生检查。 |
| **2** | **纯云端官方 Runner + 异步安全网**<br>Pure GitHub-hosted runners & async CI safety net | 永久退役自托管 Mac mini Runner（严禁出现 `self-hosted`）；默认 `ubuntu-latest`，仅 Apple/Xcode 原生编译与签名使用 `macos-latest`。<br>**远程 GitHub Actions CI 为 push 后异步兜底安全网**，严禁阻塞日常迭代等待远程 CI；若后续异步 CI 报错，**2 分钟内在 `main` 上 fix-forward**（仅公开 Release tag `v0.x.0` 或外部贡献者 PR 等待云端 CI）。 |
| **3** | **PR 独占自取消 + `ci-gate` 零取消误红 + 严格路径过滤**<br>PR-only cancel, zero cancelled false-reds & path filtering | **强制并发策略**：所有工作流必须配置 `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`（**严禁自取消 `main` 主干运行**）。<br>**强制 `ci-gate` 条件**：主 CI 末尾聚合 Job `name: CI Gate` 必须声明 `if: ${{ !cancelled() }}`（禁止 `if: always()`），彻底消除取消状态导致的假红灯。<br>多模块仓保留 `plan` 路径差量过滤（PR 跑极速快道 30–70s，`main` 异步跑全量 `-race -count=1` 与 E2E）。 |
| **4** | **本地快发 vs 云端签名里程碑发布**<br>Local fast release vs. cloud signed milestones | 日常迭代优先走**本地快发**（`make release-local` / 直接部署）；云端 `release.yml` 仅作为异步通道，用于公开里程碑（`v0.x.0`）、多平台签名桌面安装包（含 Apple Notarization / Ed25519 签名与 SHA-256 校验和）及正式商业 `.fdbpkg` 发版。 |
| **5** | **仅 Lockfile 变更预热缓存**<br>Lockfile-only cache warm | `cache-warm.yml` 仅在 lockfile（`go.sum`、`pnpm-lock.yaml`、`Cargo.lock` 等）或自身变更合入 `main` 时触发，外加每周定时（`cron: "0 4 * * 1"`）与 `workflow_dispatch`，同样使用 `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`，严禁每次 push 重复预热。 |
| **6** | **40 位 SHA 锁定 + 零凭据安全 + 仓库标准工件**<br>40-char SHA pinning, zero-credential & standard repo artifacts | 全部第三方 Action 必须锁定 **40 位 commit SHA**（附 `# vX` 注释）、`persist-credentials: false`、最小 `permissions`、全 Job `timeout-minutes`；严禁泄露凭据/私钥/`.env`/本机路径。<br>**每仓标准工件**：每个 FDBase 仓库统一维护精炼 `AGENTS.md`、`<=80` 行 `CODEBASE_MAP.md` 与统一本地快检入口 `make fast`（`scripts/fast-check.sh`）。 |

---

## 2. 组织级 Reusable Workflows（3 行即用 / 3-Line Quick Call）

所有现存与新建仓库可直接调用 `fdbase/.github` 提供的可复用工作流（支持 `@main` 自动跟随组织基线，或锁定 `@<40-char-sha>` 实现最严格防篡改）：

### 2.1 仓库卫生与安全门禁 (`reusable-hygiene.yml`)

检查零泄露凭据/私钥（含 `ghp_`/`ghs_`/`github_pat_`/`AKIA`/`AIza`/`sk-ant-`/`sk-proj-`/`sk_live_`/`npm_`/`pypi-` 与加密/明文私钥）、零跟踪 `.env` 文件、零本机路径（`/Users/<name>/`、`C:\Users\<name>\`）、全部 JSON/YAML 语法（仅在含 `Chart.yaml` 的 Helm 目录跳过 Go-template YAML）、`.github/workflows/` 与 `.github/actions/` 40 位 Action SHA 锁定、零 `self-hosted` Runner，以及**工作流安全门禁**（拦截 `run:` 中直接插值不可信 GitHub 上下文导致的脚本注入、拦截 `pwn-request` 即 `pull_request_target` 下的不安全 PR-head checkout、禁止 `permissions: write-all`、强制 Job `timeout-minutes`）：

```yaml
jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main
```

可选参数：`check-yaml`、`check-json`、`check-sha-pins`、`check-secrets`、`check-local-paths`、`forbid-self-hosted`、`check-workflow-security`（均为 boolean，默认 `true`），`yaml-ignore-regex`、`path-ignore-regex`、`timeout-minutes`（默认 `8`），以及可选的权威清单校验 `conformance-manifests`（如 `"**/fdbase-extension.json"`，内置基于 Rust `Cargo.toml`/`Cargo.lock`/`crates`/`bins` 组合 tree hash 的编译产物缓存）与 `core-ref`（默认 `"main"`）。

> **本地零延迟预检 CLI 与零漂移同步**：任意 FDBase 仓推送前优先执行本仓 `make fast`（驱动 `scripts/fast-check.sh`，~10–20s），并可在 0.1s 内直接运行与 CI 规则完全同源的卫生 CLI：
> `python3 ~/code/fdbase-dot-github/scripts/org_hygiene.py`（支持 `--json`、`--path-ignore`、`--yaml-ignore`）。仓库内嵌工作流脚本与 `scripts/` 单一事实源通过 `scripts/sync_workflows.py --check`（CI 强制零漂移校验）与 `scripts/sync_workflows.py --apply`（本地一键同步）保持完全一致。

### 2.2 Go 快慢双轨 CI (`reusable-go-ci.yml`)

自动在 PR 跑 `go test -p 4`（快道）、在 `main` / `workflow_dispatch` 跑全量测试（默认 `-race -count=1`；当显式指定 `cgo-enabled: "0"` 且 `race: "auto"` 时自动安全降级为 `CGO_ENABLED=0 go test -count=1` 避免 `-race` 与 `CGO_ENABLED=0` 冲突，传 `race: "true"` 则额外追加独立 `CGO_ENABLED=1 go test -race -count=1` 轮次），内置基于依赖锁文件的 `~/go/pkg/mod` + `~/.cache/go-build` 缓存（兼容无外部依赖的纯标准库 `go.mod`）：

```yaml
jobs:
  go:
    uses: fdbase/.github/.github/workflows/reusable-go-ci.yml@main
    with:
      working-directory: "."
      mode: "auto" # auto | fast | full
```

可选参数：`go-version`、`go-version-file`、`race`（`auto` | `true` | `false`，默认 `auto`）、`test-packages`（默认 `./...`）、`test-parallel`（默认 `4`）、`run-vet`（默认 `true`）、`cgo-enabled`（如 `"0"`）、`extra-command`、`conformance-manifests`（如 `"**/fdbase-extension.json"`，基于 Rust `fdbase-conformance` 与 Cargo 编译产物缓存）、`core-ref`（默认 `"main"`）、`cache-key-files`（默认 `**/go.sum`）、`timeout-minutes`（默认 `12`）。

### 2.3 Node 22 + pnpm 12 CI (`reusable-pnpm-ci.yml`)

使用 `pnpm install --frozen-lockfile --prefer-offline`（零外部依赖无 `pnpm-lock.yaml` 时自动兼容 `pnpm install --prefer-offline`），并行执行 `check-command` 与 `test-command`，再执行 `build-command`：

```yaml
jobs:
  web:
    uses: fdbase/.github/.github/workflows/reusable-pnpm-ci.yml@main
    with:
      working-directory: "."
      check-command: "pnpm run typecheck"
      test-command: "pnpm test"
      build-command: "pnpm run build"
```

可选参数：`node-version`（默认 `22`）、`pnpm-version`（默认 `12`；设为空字符串 `""` 时自动读取 `package.json` 的 `packageManager` 字段避免双版本冲突）、`lockfile-path`、`conformance-manifests`、`core-ref`、`node-options`（默认 `--max-old-space-size=2048`）、`timeout-minutes`（默认 `10`）。任意命令设为空字符串 `""` 即可跳过。

### 2.4 权威扩展与本体一致性门禁 (`reusable-conformance.yml`)

供生态模块与第三方插件/模板仓（如 `fdbase/fdbase` 下的 `plugins/` 及第三方扩展仓）一键调用主仓 Rust `fdbase-conformance` 校验全部 `fdbase-extension.json`、`ontology.json` / `ontology.yaml`、可选 `fitout.json` 与 `openapi.json`，彻底消除本地宽松校验脚本漏检宿主保留事件或契约漂移：

```yaml
jobs:
  conformance:
    uses: fdbase/.github/.github/workflows/reusable-conformance.yml@main
    with:
      manifest-glob: "**/fdbase-extension.json"
      check-ontology: true
```

可选参数：`manifest-glob`（默认 `"**/fdbase-extension.json"`）、`ontology-glob`（默认 `"**/ontology.json, **/ontology.yaml"`）、`fitout-glob`（默认 `""`）、`openapi-glob`（默认 `""`）、`check-ontology`（默认 `true`）、`exclude-regex`、`require-match`（默认 `true`）、`core-ref`（默认 `"main"`）、`timeout-minutes`（默认 `15`）。

### 2.5 商业行业精装样板房 CI 与发版流水线 (`reusable-fitout-ci.yml`)

面向 `fdbase/fitouts` **闭源商业私有 Monorepo（Private · All Rights Reserved，同时兼容单包 `fitout-*` 仓库）** 的一站式确定性验房、双打包防篡改与签名 `.fdbpkg` 发版流水线（对外仅通过官网 `fdbase.com` 展示实机效果，向付费客户与授权 FDE 交付签名 `.fdbpkg`；详见 [第 5 章](#5-fit-out-行业样板间仓库fdbasefitouts-标准-ci-接入规范)）：

```yaml
jobs:
  fitout-ci:
    permissions:
      contents: write
    uses: fdbase/.github/.github/workflows/reusable-fitout-ci.yml@main
    with:
      fitout_slug: "fitout-foreign-trade"
      core_ref: "main"
      run_eval: true
    secrets:
      FITOUT_SIGNING_KEY: ${{ secrets.FITOUT_SIGNING_KEY }}

  ci-gate:
    name: CI Gate
    needs: [fitout-ci]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_FITOUT: ${{ needs.fitout-ci.result }}
        run: |
          set -euo pipefail
          [[ "${RES_FITOUT}" == "success" || "${RES_FITOUT}" == "skipped" ]] || exit 1
```

可选参数：`fitout_slug`（默认读取 `fitout.json`）、`bundle_dir`（默认 `"."`，Monorepo 下传子目录如 `"fitout-foreign-trade"`）、`core_ref`（默认 `"main"`）、`run_eval`（默认 `true`）、`pack_release`（默认 `false`，`v*` 或 `<slug>/v*` Tag 自动触发发版）、`publish_release`（默认 `true`，控制是否在匹配 Tag 上发布 GitHub Release）；可选 Secret：`FITOUT_SIGNING_KEY`；对外暴露 `workflow_call.outputs`：`slug`（解析并校验后的 Fit-Out slug）与 `version`（解析后的发版版本号），供调用方下游发布/通知 Job 直接消费。

### 2.6 Rust 快慢双轨 CI (`reusable-rust-ci.yml`)

自动在 PR 跑 `cargo fmt --all -- --check` + `cargo clippy --workspace --all-targets -- -D warnings` + `cargo test`（快道），在 `main` / `workflow_dispatch` 追加 `cargo build --workspace --release`（全量），内置 `Swatinem/rust-cache`：

```yaml
jobs:
  rust:
    uses: fdbase/.github/.github/workflows/reusable-rust-ci.yml@main
    with:
      working-directory: "."
      mode: "auto" # auto | fast | full
```

可选参数：`working-directory`（默认 `"."`）、`mode`（`auto` | `fast` | `full`）、`run-fmt`（默认 `true`）、`run-clippy`（默认 `true`）、`test-args`（默认 `"--workspace"`）、`extra-command`、`conformance-manifests`（可选，如 `"**/fdbase-extension.json"`，调用 Rust `fdbase-conformance manifest --path`）、`core-ref`（默认 `"main"`）、`timeout-minutes`（默认 `15`）。

### 2.7 Python 可复用 CI (`reusable-python-ci.yml`)

3 行即用的 Python 确定性 CI，内置依赖缓存与可选 lint / test 命令配置：

```yaml
jobs:
  python:
    uses: fdbase/.github/.github/workflows/reusable-python-ci.yml@main
    with:
      working-directory: "."
      python-version: "3.12"
```

可选参数：`working-directory`（默认 `"."`）、`python-version`（默认 `"3.12"`）、`install-command`（安装依赖命令，如 `pip install -r requirements.txt` 或 `uv sync`）、`lint-command`（可选静态检查命令，留空跳过）、`test-command`（默认 `python3 -m unittest discover -s tests -v`）、`cache`（如 `"pip"` 或 `""` 禁用缓存）、`timeout-minutes`（默认 `10`）。

### 2.8 组织健康哨兵与 `actionlint` 静态分析

- **`health-sentinel.yml`**（每周一 05:00 UTC + `workflow_dispatch`）：调用 `scripts/org_health_audit.py` 自动从文档中提取并校验外链可用性（auto-extracted doc URL verification）、巡检线上主图/Atom 源可用性、Apache-2.0 许可根隔离以及各公开仓工作流 SHA 锁定与 Node 20 漂移，并向 `GITHUB_STEP_SUMMARY` 输出实时全组织 CI 状态仪表盘（live org-wide CI status dashboard，零 PR 耗时税）。
- **`actionlint` v1.7.12**：`fdbase/.github` 自检 CI 通过 SHA-256 校验安装并缓存 `actionlint` v1.7.12，对全部 `.github/workflows/*.yml` 执行 GitHub Actions 表达式类型检查与 ShellCheck 静态分析。

---

## 3. 组织已验证 Action SHA 速查表 / Approved Action SHAs

> 所有下列 Action 均已验证运行于 **Node 24** 或原生二进制（零 Node 20 弃用告警），由 `.github/dependabot.yml` 每周自动巡检更新，并与 `.github/workflows/*.yml` 通过 `tests/test_workflows.py` 强制一致性校验。

| Action | 40-char Commit SHA | Tag |
| :--- | :--- | :--- |
| `actions/checkout` | `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` | `# v7.0.1` |
| `actions/cache` | `actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9` | `# v6.1.0` |
| `actions/setup-go` | `actions/setup-go@d8cbb8045d7f43706b9177cceb36c1f91a6644d5` | `# v7.1.0` |
| `actions/setup-node` | `actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` | `# v7.2.0` |
| `pnpm/action-setup` | `pnpm/action-setup@73e46992e05b19abd31f2f3c20e0e7370d762115` | `# v6.1.1` |
| `actions/setup-python` | `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | `# v7.1.0` |
| `dtolnay/rust-toolchain` | `dtolnay/rust-toolchain@e3de266d830a87de7ef0d2a8fd0427848d6e58f1` | `# stable` |
| `Swatinem/rust-cache` | `Swatinem/rust-cache@d1527c8f67ef9af357290475d4af4b0fab8f12e0` | `# v2.9.3` |
| `actions/setup-java` | `actions/setup-java@d1374f8ac74474200d16ef8ecee22c7ae7a51880` | `# v6.3.0` |
| `gradle/actions/setup-gradle` | `gradle/actions/setup-gradle@e8fca55a592a1b6a1217db26eec54c8faaf5aceb` | `# v6.5.0` |
| `actions/upload-artifact` | `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9` | `# v7.0.2` |
| `actions/download-artifact` | `actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333` | `# v8.0.2` |
| `softprops/action-gh-release` | `softprops/action-gh-release@4b16ca36ffa01f3b44351ceb81325d21f48602d5` | `# v3.1.1` |

---

## 4. 新仓开箱即用模板 / Quick-Start Copy-Paste Templates

### 4.1 Go Repository (`.github/workflows/ci.yml`)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  go:
    uses: fdbase/.github/.github/workflows/reusable-go-ci.yml@main
    with:
      working-directory: "."
      mode: "auto"

  ci-gate:
    name: CI Gate
    needs: [hygiene, go]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Verify gates
        env:
          RES_HYGIENE: ${{ needs.hygiene.result }}
          RES_GO: ${{ needs.go.result }}
        run: |
          set -euo pipefail
          for res in "${RES_HYGIENE}" "${RES_GO}"; do
            [[ "${res}" == "success" || "${res}" == "skipped" ]] || exit 1
          done
```

### 4.2 Node / pnpm Repository (`.github/workflows/ci.yml`)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  pnpm:
    uses: fdbase/.github/.github/workflows/reusable-pnpm-ci.yml@main
    with:
      working-directory: "."
      check-command: "pnpm run typecheck"
      test-command: "pnpm test"
      build-command: "pnpm run build"

  ci-gate:
    name: CI Gate
    needs: [hygiene, pnpm]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Verify gates
        env:
          RES_HYGIENE: ${{ needs.hygiene.result }}
          RES_PNPM: ${{ needs.pnpm.result }}
        run: |
          set -euo pipefail
          for res in "${RES_HYGIENE}" "${RES_PNPM}"; do
            [[ "${res}" == "success" || "${res}" == "skipped" ]] || exit 1
          done
```

### 4.3 Python Repository (`.github/workflows/ci.yml`)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  python:
    uses: fdbase/.github/.github/workflows/reusable-python-ci.yml@main
    with:
      working-directory: "."
      python-version: "3.12"
      test-command: "python3 -m unittest discover -s tests -v"

  ci-gate:
    name: CI Gate
    needs: [hygiene, python]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_HYGIENE: ${{ needs.hygiene.result }}
          RES_PY: ${{ needs.python.result }}
        run: |
          set -euo pipefail
          for res in "${RES_HYGIENE}" "${RES_PY}"; do
            [[ "${res}" == "success" || "${res}" == "skipped" ]] || exit 1
          done
```

### 4.4 Rust Repository (`.github/workflows/ci.yml`)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  rust:
    uses: fdbase/.github/.github/workflows/reusable-rust-ci.yml@main
    with:
      working-directory: "."
      mode: "auto"

  ci-gate:
    name: CI Gate
    needs: [hygiene, rust]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_HYGIENE: ${{ needs.hygiene.result }}
          RES_RUST: ${{ needs.rust.result }}
        run: |
          set -euo pipefail
          for res in "${RES_HYGIENE}" "${RES_RUST}"; do
            [[ "${res}" == "success" || "${res}" == "skipped" ]] || exit 1
          done
```

### 4.5 Native Mobile Clients (`apps/android/` & `apps/ios/`)

Android (`apps/android/` in `fdbase/fdbase`) and iOS (`apps/ios/` in `fdbase/fdbase`) run deterministic platform-specific CI jobs (with path filtering in the monorepo or standalone templates for downstream mobile forks):

#### Android (`apps/android/` — `ubuntu-latest`, JDK 21)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  android:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/setup-java@d1374f8ac74474200d16ef8ecee22c7ae7a51880 # v6.3.0
        with:
          distribution: temurin
          java-version: "21"
      - uses: gradle/actions/setup-gradle@e8fca55a592a1b6a1217db26eec54c8faaf5aceb # v6.5.0
      - run: ./gradlew --build-cache --parallel check :app:assembleDebug

  ci-gate:
    name: CI Gate
    needs: [hygiene, android]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_HYGIENE: ${{ needs.hygiene.result }}
          RES_ANDROID: ${{ needs.android.result }}
        run: |
          set -euo pipefail
          for res in "${RES_HYGIENE}" "${RES_ANDROID}"; do
            [[ "${res}" == "success" || "${res}" == "skipped" ]] || exit 1
          done
```

#### iOS (`apps/ios/` — `macos-latest`, Swift 6 / Xcode)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  ios:
    runs-on: macos-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9 # v6.1.0
        with:
          path: |
            .build
            .derived-data
            ~/Library/Caches/org.swift.swiftpm
          key: ios-spm-${{ runner.os }}-${{ hashFiles('Package.resolved', 'Package.swift') }}
          restore-keys: |
            ios-spm-${{ runner.os }}-
      - run: swift test --disable-index-store --parallel -Xswiftc -warnings-as-errors

  ci-gate:
    name: CI Gate
    needs: [hygiene, ios]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_HYGIENE: ${{ needs.hygiene.result }}
          RES_IOS: ${{ needs.ios.result }}
        run: |
          set -euo pipefail
          for res in "${RES_HYGIENE}" "${RES_IOS}"; do
            [[ "${res}" == "success" || "${res}" == "skipped" ]] || exit 1
          done
```

### 4.6 Lockfile-Only Cache Warm (`.github/workflows/cache-warm.yml`)

```yaml
name: Cache Warm

on:
  push:
    branches: [main]
    paths:
      - "**/go.sum"
      - "**/pnpm-lock.yaml"
      - "**/Cargo.lock"
      - ".github/workflows/cache-warm.yml"
  schedule:
    - cron: "0 4 * * 1"
  workflow_dispatch:

concurrency:
  group: cache-warm-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read
```

### 4.7 Pure-Rust Plugin & Sidecar Suite (`plugins/` & Third-Party Plugin Repos)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  rust:
    uses: fdbase/.github/.github/workflows/reusable-rust-ci.yml@main
    with:
      working-directory: "."
      mode: "auto"
      conformance-manifests: "**/fdbase-extension.json"

  ci-gate:
    name: CI Gate
    needs: [hygiene, rust]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_HYGIENE: ${{ needs.hygiene.result }}
          RES_RUST: ${{ needs.rust.result }}
        run: |
          set -euo pipefail
          for res in "${RES_HYGIENE}" "${RES_RUST}"; do
            [[ "${res}" == "success" || "${res}" == "skipped" ]] || exit 1
          done
```

### 4.8 仓库标准工件契约 / Standard Repo Artifacts (`AGENTS.md`, `CODEBASE_MAP.md`, `make fast`)

每个 FDBase 仓库必须维护三项轻量标准工件，确保人类与 AI Agent 均能在 30 秒内上手并安全直推 `main`：

| 工件 / Artifact | 规范要求 / Requirement |
| :--- | :--- |
| **`AGENTS.md`** | 精炼声明本仓定位、核心约束、常用本地命令与高危红线，避免冗长重复文档。 |
| **`CODEBASE_MAP.md`** | **严格 `<=80` 行**，一目了然列出核心目录、关键入口与模块边界，供 Agent 零盲扫定位代码。 |
| **`Makefile` (`make fast`) + `scripts/fast-check.sh`** | 可执行（`chmod +x`）、兼容 macOS 默认 **Bash 3.2**、支持 `--all` 全量参数；默认 `make fast` 在 ~10–20s 内完成零凭据卫生检查、语法/类型/快测验绿，是直推 `main` 前的唯一本地门禁。 |

---

## 5. Fit-Out 行业样板间仓库（`fdbase/fitouts`）标准 CI 接入规范

> **商业仓库属性（Private · All Rights Reserved）**：`fdbase/fitouts` Layer 4 行业精装样板房 Monorepo 为 **闭源商业私有仓（Private，严禁设为 Public）**；对外仅通过官网 [`fdbase.com`](https://fdbase.com) 展示实机效果与预约演示，向付费客户及授权 FDE 交付离线可验签的签名 `.fdbpkg` 精装包。

`fdbase/fitouts` 必须零 Fork、零重编译 `fdbased`，通过 `bundle_dir` 矩阵调用同组织公开仓 `fdbase/.github` 提供的可复用工作流 `reusable-fitout-ci.yml` 执行三段确定性门禁与私有发版（完全兼容 Private 私有仓权限与 `PROPRIETARY`/`UNLICENSED` 商业许可证清单）：

1. **`hygiene-and-conformance`**：零明文密钥/零本机路径/JSON & YAML 语法/40 位 Action SHA 卫生检查 → 兼容 `PROPRIETARY`/`UNLICENSED` 商业 `license` 校验 → 匿名浅拉取公开仓 `fdbase/fdbase`（`core_ref`，避免 Private 仓 `GITHUB_TOKEN` 跨仓 403）编译 Rust `fdbase-conformance` 与 `fdbase-updater` → 依次执行 `fdbase-conformance manifest --path fdbase-extension.json`、`fdbase-conformance ontology --path`（支持 `ontology.json` 与 `ontology.yaml`）、`fdbase-conformance fitout --path fitout.json --json`（校验 `passed == true && failed_count == 0` 含 RFC 7396 L5 保留检查），以及在 `run_eval: true` 且存在 `evals/*.yaml` 时校验 eval 套件并运行包内单测。
2. **`deterministic-pack-verify`**：使用 Rust `fdbase-updater keygen` 生成隔离临时 Ed25519 密钥对 → 两次确定性打包 `.fdbpkg` 验证 **SHA-256 比特级完全一致** → 离线 `fdbase-updater sign` + `fdbase-updater verify` 与 `fdbase-conformance fitout` 通过 → 翻转 1 字节验证 **硬拒绝**。
3. **`release-bundle`**（仅 `refs/tags/v*`、`refs/tags/<slug>/v*` 或 `pack_release: true` 时触发）：使用可选 Secret `FITOUT_SIGNING_KEY`（兼容 32 字节 Rust 种子与 64 字节旧私钥）经 `fdbase-updater sign`/`verify` 签发正式商业交付包 `<slug>-<ver>.fdbpkg` + `.sig` 并产出唯一校验文件 `<slug>-<ver>.sha256`（单包仓及 `<slug>/v*` Tag 同步产出 `SHA256SUMS.txt`，避免 Monorepo 并发全局 `v*` Tag 文件名冲突），上传私有 Workflow Artifact 并在匹配 Tag 上自动发布私有 GitHub Release（仅限组织内部/授权 FDE 下载交付，严禁公开传播）。

### 5.1 标准调用示例（`.github/workflows/ci-release.yml`）

```yaml
name: Fit-Out CI & Release
on:
  push: { branches: [main], tags: ["v*", "fitout-*/v*"] }
  pull_request: { branches: [main] }
  workflow_dispatch:
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
permissions: { contents: read }
jobs:
  fitout-ci:
    permissions: { contents: write }
    uses: fdbase/.github/.github/workflows/reusable-fitout-ci.yml@main
    with: { fitout_slug: "fitout-foreign-trade", bundle_dir: "fitout-foreign-trade", core_ref: "main", run_eval: true }
    secrets: { FITOUT_SIGNING_KEY: ${{ secrets.FITOUT_SIGNING_KEY }} }

  ci-gate:
    name: CI Gate
    needs: [fitout-ci]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_FITOUT: ${{ needs.fitout-ci.result }}
        run: |
          set -euo pipefail
          [[ "${RES_FITOUT}" == "success" || "${RES_FITOUT}" == "skipped" ]] || exit 1
```

### 5.2 完整 Inputs / Secrets / Outputs 契约

| 参数 / Secret / Output | 类型 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- |
| `with.fitout_slug` | `string` | `""` | 可选；传值时强校验与 `fitout.json` / `fdbase-extension.json` 的 `slug` 严格一致，留空自动读取 `fitout.json` |
| `with.bundle_dir` | `string` | `"."` | 可选；Fit-Out 包在仓库内的相对子目录（单包仓默认 `"."`，`fdbase/fitouts` Monorepo 传 `"fitout-law-firm"` 等） |
| `with.core_ref` | `string` | `"main"` | 拉取 `fdbase/fdbase` 编译 Rust `fdbase-conformance` 与 `fdbase-updater` 的分支、Tag 或 Commit SHA（内置基于 `Cargo.toml`/`Cargo.lock`/`crates`/`bins` tree hash 的编译产物缓存） |
| `with.run_eval` | `boolean` | `true` | 当仓库存在 `evals/*.yaml`（或 `*.yml`）时校验 eval 套件并运行包内单测 |
| `with.pack_release` | `boolean` | `false` | 设为 `true` 时在非 Tag 分支也产出 `<slug>-<ver>.fdbpkg` + `<slug>-<ver>.sha256` Artifact（`v*` 与 `<slug>/v*` Tag 自动触发） |
| `with.publish_release` | `boolean` | `true` | 设为 `true` 时在匹配 Tag 上自动发布 GitHub Release（设为 `false` 仅上传私有 Workflow Artifact） |
| `secrets.FITOUT_SIGNING_KEY` | `secret` | 可选 | Base64 编码的 Ed25519 私钥（64 字节私钥或 32 字节种子）；配置后强制 `--require-signature` 验签，未配置则打包未签名确定性归档并发出 Warning |
| `outputs.slug` | `output` | — | `workflow_call.outputs.slug`：解析并校验后的 Fit-Out `slug`，供调用方下游发布/通知 Job 引用 |
| `outputs.version` | `output` | — | `workflow_call.outputs.version`：解析后的 Fit-Out 版本号（如 `1.0.0`），供调用方下游发布/通知 Job 引用 |

> **最小权限说明**：调用方工作流顶层保持 `permissions: { contents: read }`，仅在调用 `reusable-fitout-ci.yml` 的 Job 上声明 `permissions: { contents: write }`（用于 `v*` Tag 发布 GitHub Release）。若仓库启用分支 Ruleset，建议额外追加标准 5 行 `CI Gate` 聚合 Job（`needs: [fitout-ci]`、`if: ${{ !cancelled() }}`）供 Ruleset 稳定绑定。

---

## 6. 分支保护与直推协同 / Recommended Branch Ruleset & Trunk-Based Governance

在仓库 `Settings → Rules → Rulesets` 为 `main` 启用最小确定性保护（兼顾 AI-Native 主干直推与外部 PR 安全门禁）：
- 禁止删除 `main` (`deletion`)、禁止强推 (`non_fast_forward`)
- Required status checks：仅绑定单一稳定检查 **`CI Gate`**（严禁绑定 `AI Independent Audit` 或内部细粒度 Job 名）；外部贡献者 PR 与公开里程碑 Tag 必须等待 `CI Gate` 变绿
- 内部维护者日常迭代遵循主干快车道：本地 `make fast`（~10–20s）验绿后直推 `main`，云端 CI 异步兜底（若报错 2 分钟内直接在 `main` 上 fix-forward）
