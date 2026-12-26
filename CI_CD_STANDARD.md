# FDBase Organization CI/CD Standard (DECISIONS #23)

> **适用范围 / Scope**：[`github.com/fdbase`](https://github.com/fdbase) 组织下全部现有与未来仓库（`fdbase`、`desktop`、`ios`、`android`、`plugins`、`templates`、`registry`、`site` 及新增扩展/工具仓）。
>
> **English Summary**: Every repository under `github.com/fdbase` follows one ultra-fast, deterministic, zero-AI-review, 100% GitHub-hosted CI/CD baseline. All always-on cloud AI review gates and Mac mini self-hosted runners are permanently retired.

---

## 1. 六条铁律 / Six Non-Negotiable Rules

| # | 规则 / Rule | 说明 / Standard |
| :--- | :--- | :--- |
| **1** | **零常驻 AI Review 闸门**<br>Zero always-on AI review | 永久下线 `ai-audit.yml` 与 Ruleset 必过项 `AI Independent Audit`；高危安全审计按需/发版前人工触发。所有合并前卡点 100% 依赖确定性编译、单测、Schema/OpenAPI/Conformance 与卫生检查。 |
| **2** | **纯云端官方 Runner**<br>Pure GitHub-hosted runners | 永久退役全部自托管 Mac mini Runner。默认一律使用 `ubuntu-latest`；仅 Apple/Xcode 原生编译与签名场景使用 `macos-latest`。严禁在任何工作流中出现 `self-hosted` 标签。 |
| **3** | **严格路径过滤（PR + Push）**<br>Strict path filtering | 多模块仓库通过轻量 `plan` Job 按改动路径计算受影响模块：PR 比较 `base.sha...HEAD`，`push` 到 `main` 在 `github.event.before` 有效时同样按 `before...HEAD` 差量过滤（`workflow_dispatch` 或根配置/工作流改动回退全量）。改文档/前端绝不触发后端或 Xcode 构建。 |
| **4** | **PR 极速快道 vs `main` 全量慢道**<br>Fast PR lane vs Full `main` lane | PR 跑确定性快速单测（Go 跳过 `-race` 税、Rust 用 debug 编译、单 Runner 零排队，目标 30–70s）；`main` 合入与发版跑全量 `-race -count=1`、E2E 与多架构/Release 构建。 |
| **5** | **仅 Lockfile 变更预热缓存**<br>Lockfile-only cache warm | `cache-warm.yml` 仅在 lockfile（`go.sum`、`pnpm-lock.yaml`、`Cargo.lock` 等）或自身变更合入 `main` 时触发，外加每周定时（`cron: "0 4 * * 1"`）与 `workflow_dispatch`，严禁每次 push 重复预热。 |
| **6** | **40 位 SHA 锁定 + 单一 `CI Gate`**<br>SHA-pinned actions & `CI Gate` | 全部第三方 Action 必须锁定 40 位 commit SHA（附 `# vX` 注释）；每个主 CI 工作流末尾聚合单一稳定 Job `name: CI Gate`（`if: always()`），供分支 Ruleset 统一绑定；所有 Job 必须配置 `timeout-minutes` 与最小 `permissions`。 |

---

## 2. 组织级 Reusable Workflows（3 行即用 / 3-Line Quick Call）

所有现存与新建仓库可直接调用 `fdbase/.github` 提供的可复用工作流（支持 `@main` 自动跟随组织基线，或锁定 `@<40-char-sha>` 实现最严格防篡改）：

### 2.1 仓库卫生与安全门禁 (`reusable-hygiene.yml`)

检查零泄露凭据/私钥、零跟踪 `.env` 文件、零本机路径（`/Users/<name>/`、`C:\Users\<name>\`）、全部 YAML 语法、40 位 Action SHA 锁定及零 `self-hosted` Runner：

```yaml
jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main
```

可选参数：`check-yaml`、`check-json`、`check-sha-pins`、`check-secrets`、`check-local-paths`、`forbid-self-hosted`（均为 boolean，默认 `true`），`yaml-ignore-regex`、`path-ignore-regex`，以及可选的权威清单校验 `conformance-manifests`（如 `"**/fdbase-extension.json"`）与 `core-ref`（默认 `"main"`）。

### 2.2 Go 快慢双轨 CI (`reusable-go-ci.yml`)

自动在 PR 跑 `go test -p 4`（快道）、在 `main` / `workflow_dispatch` 跑 `go test -p 4 -race -count=1`（全量），内置统一 `~/go/pkg/mod` + `~/.cache/go-build` 缓存（兼容无外部依赖的纯标准库 `go.mod`）：

```yaml
jobs:
  go:
    uses: fdbase/.github/.github/workflows/reusable-go-ci.yml@main
    with:
      working-directory: "."
      mode: "auto" # auto | fast | full
```

可选参数：`go-version`、`go-version-file`、`test-packages`（默认 `./...`）、`test-parallel`（默认 `4`）、`run-vet`（默认 `true`）、`cgo-enabled`（如 `"0"`）、`extra-command`、`conformance-manifests`（如 `"**/fdbase-extension.json"`，复用已安装的 Go 工具链编译执行主仓权威 `fdbase-conformance manifest`）、`core-ref`（默认 `"main"`）、`cache-key-files`（默认 `**/go.sum`）、`timeout-minutes`（默认 `12`）。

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

可选参数：`node-version`（默认 `22`）、`pnpm-version`（默认 `12`）、`lockfile-path`、`conformance-manifests`、`core-ref`、`node-options`（默认 `--max-old-space-size=2048`）、`timeout-minutes`（默认 `10`）。任意命令设为空字符串 `""` 即可跳过。

### 2.4 权威扩展与本体一致性门禁 (`reusable-conformance.yml`)

供任何插件、模板或索引仓库（`fdbase/plugins`、`fdbase/templates`、`fdbase/registry` 等）一键调用主仓 `fdbase-conformance` 校验全部 `fdbase-extension.json` 与 `ontology.yaml`，彻底消除本地宽松校验脚本漏检宿主保留事件或契约漂移：

```yaml
jobs:
  conformance:
    uses: fdbase/.github/.github/workflows/reusable-conformance.yml@main
    with:
      manifest-glob: "**/fdbase-extension.json"
      check-ontology: true
```

可选参数：`manifest-glob`（默认 `"**/fdbase-extension.json"`）、`ontology-glob`（默认 `"**/ontology.yaml"`）、`check-ontology`（默认 `true`）、`exclude-regex`、`require-match`（默认 `true`）、`core-ref`（默认 `"main"`）、`timeout-minutes`（默认 `10`）。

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
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_FITOUT: ${{ needs.fitout-ci.result }}
        run: |
          set -euo pipefail
          [[ "${RES_FITOUT}" == "success" || "${RES_FITOUT}" == "skipped" ]] || exit 1
```

可选参数：`fitout_slug`（默认读取 `fitout.json`）、`bundle_dir`（默认 `"."`，Monorepo 下传子目录如 `"fitout-foreign-trade"`）、`core_ref`（默认 `"main"`）、`run_eval`（默认 `true`）、`pack_release`（默认 `false`，`v*` Tag 自动触发发版）；可选 Secret：`FITOUT_SIGNING_KEY`。

---

## 3. 组织已验证 Action SHA 速查表 / Approved Action SHAs

| Action | 40-char Commit SHA | Tag |
| :--- | :--- | :--- |
| `actions/checkout` | `actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803` | `# v6` |
| `actions/cache` | `actions/cache@caa296126883cff596d87d8935842f9db880ef25` | `# v5` |
| `actions/setup-go` | `actions/setup-go@924ae3a1cded613372ab5595356fb5720e22ba16` | `# v6` |
| `actions/setup-node` | `actions/setup-node@249970729cb0ef3589644e2896645e5dc5ba9c38` | `# v6` |
| `pnpm/action-setup` | `pnpm/action-setup@b906affcce14559ad1aafd4ab0e942779e9f58b1` | `# v4` |
| `actions/setup-python` | `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | `# v7.1.0` |
| `dtolnay/rust-toolchain` | `dtolnay/rust-toolchain@e3de266d830a87de7ef0d2a8fd0427848d6e58f1` | `# stable` |
| `Swatinem/rust-cache` | `Swatinem/rust-cache@d1527c8f67ef9af357290475d4af4b0fab8f12e0` | `# v2.9.3` |
| `actions/setup-java` | `actions/setup-java@b6effb05e454b25005698d916606bdc6ffcbf961` | `# v4` |
| `gradle/actions/setup-gradle` | `gradle/actions/setup-gradle@e8fca55a592a1b6a1217db26eec54c8faaf5aceb` | `# v4` |
| `actions/upload-artifact` | `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9` | `# v7.0.2` |
| `actions/download-artifact` | `actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333` | `# v8.0.2` |
| `softprops/action-gh-release` | `softprops/action-gh-release@b8fc24e13ab96efed5a0dd7ec0e96411a26065e3` | `# v3.1.0` |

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
  cancel-in-progress: true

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
    if: always()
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
  cancel-in-progress: true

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
    if: always()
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
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  python:
    name: Python Tests
    runs-on: ubuntu-latest
    timeout-minutes: 8
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.12"
          cache: "pip"
      - run: |
          set -euo pipefail
          if [[ -f requirements.txt ]]; then pip install -r requirements.txt; fi
          python3 -m unittest discover -s tests -v

  ci-gate:
    name: CI Gate
    needs: [hygiene, python]
    if: always()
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
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  rust:
    name: Rust Check & Test
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6
      - uses: dtolnay/rust-toolchain@e3de266d830a87de7ef0d2a8fd0427848d6e58f1 # stable
        with:
          components: clippy, rustfmt
      - uses: Swatinem/rust-cache@d1527c8f67ef9af357290475d4af4b0fab8f12e0 # v2.9.3
      - name: Format, Clippy & Test (PR debug / main release)
        env:
          EVENT_NAME: ${{ github.event_name }}
        run: |
          set -euo pipefail
          cargo fmt --all -- --check
          cargo clippy --workspace --all-targets -- -D warnings
          cargo test --workspace
          if [[ "${EVENT_NAME}" != "pull_request" ]]; then
            cargo build --workspace --release
          fi

  ci-gate:
    name: CI Gate
    needs: [hygiene, rust]
    if: always()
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

### 4.5 Native Mobile Repositories (Standalone `fdbase/android` & `fdbase/ios`)

Android (`fdbase/android`) and iOS (`fdbase/ios`) live in independent pure-native repositories so each platform runs its own deterministic CI without cross-platform path-filter bloat:

#### Android (`fdbase/android` — `ubuntu-latest`, JDK 21)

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
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  android:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6
      - uses: actions/setup-java@b6effb05e454b25005698d916606bdc6ffcbf961 # v4
        with:
          distribution: temurin
          java-version: "21"
      - uses: gradle/actions/setup-gradle@e8fca55a592a1b6a1217db26eec54c8faaf5aceb # v4
      - run: ./gradlew --build-cache --parallel check :app:assembleDebug

  ci-gate:
    name: CI Gate
    needs: [hygiene, android]
    if: always()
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

#### iOS (`fdbase/ios` — `macos-latest`, Swift 6 / Xcode)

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
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  hygiene:
    uses: fdbase/.github/.github/workflows/reusable-hygiene.yml@main

  ios:
    runs-on: macos-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6
      - uses: actions/cache@caa296126883cff596d87d8935842f9db880ef25 # v5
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
    if: always()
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
  cancel-in-progress: true

permissions:
  contents: read
```

### 4.7 Go Ecosystem Plugin & Sidecar Suite (`fdbase/plugins`)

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
  cancel-in-progress: true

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
      cgo-enabled: "0"
      conformance-manifests: "**/fdbase-extension.json"

  ci-gate:
    name: CI Gate
    needs: [hygiene, go]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_HYGIENE: ${{ needs.hygiene.result }}
          RES_GO: ${{ needs.go.result }}
        run: |
          set -euo pipefail
          for res in "${RES_HYGIENE}" "${RES_GO}"; do
            [[ "${res}" == "success" || "${res}" == "skipped" ]] || exit 1
          done
```

---

## 5. Fit-Out 行业样板间仓库（`fdbase/fitouts`）标准 CI 接入规范

> **商业仓库属性（Private · All Rights Reserved）**：`fdbase/fitouts` Layer 4 行业精装样板房 Monorepo 为 **闭源商业私有仓（Private，严禁设为 Public）**；对外仅通过官网 [`fdbase.com`](https://fdbase.com) 展示实机效果与预约演示，向付费客户及授权 FDE 交付离线可验签的签名 `.fdbpkg` 精装包。

`fdbase/fitouts` 必须零 Fork、零重编译 `fdbased`，通过 `bundle_dir` 矩阵调用同组织公开仓 `fdbase/.github` 提供的可复用工作流 `reusable-fitout-ci.yml` 执行三段确定性门禁与私有发版（完全兼容 Private 私有仓权限与 `PROPRIETARY`/`UNLICENSED` 商业许可证清单）：

1. **`hygiene-and-conformance`**：零明文密钥/零本机路径/JSON & YAML 语法/40 位 Action SHA 卫生检查 → 兼容 `PROPRIETARY`/`UNLICENSED` 商业 `license` 校验 → 匿名浅拉取公开仓 `fdbase/fdbase`（`core_ref`，避免 Private 仓 `GITHUB_TOKEN` 跨仓 403）编译 `fdbase-conformance` 与 `fdbase` CLI → 依次执行 `fdbase-conformance manifest fdbase-extension.json`、`fdbase-conformance ontology ontology.yaml`（存在时）、`fdbase-conformance fitout .`（**强制 `PASS Gold`**），以及在 `run_eval: true` 且存在 `evals/*.yaml` 时执行 `fdbase eval run`。
2. **`deterministic-pack-verify`**：使用隔离临时 Ed25519 密钥对两次打包 `.fdbpkg` 验证 **SHA-256 比特级完全一致** → 离线 `fdbase fitout verify --require-signature` 与包级 Gold 验房通过 → 翻转 1 字节验证 **硬拒绝**。
3. **`release-bundle`**（仅 `refs/tags/v*` 或 `pack_release: true` 时触发）：使用可选 Secret `FITOUT_SIGNING_KEY` 签发正式商业交付包 `<slug>-<ver>.fdbpkg` 并校验签名与 `SHA256SUMS.txt`，上传私有 Workflow Artifact 并在 `v*` Tag 上自动发布私有 GitHub Release（仅限组织内部/授权 FDE 下载交付，严禁公开传播）。

### 5.1 标准调用示例（`.github/workflows/ci-release.yml`）

```yaml
name: Fit-Out CI & Release
on:
  push: { branches: [main], tags: ["v*"] }
  pull_request: { branches: [main] }
  workflow_dispatch:
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
permissions: { contents: read }
jobs:
  fitout-ci:
    permissions: { contents: write }
    uses: fdbase/.github/.github/workflows/reusable-fitout-ci.yml@main
    with: { fitout_slug: "fitout-foreign-trade", core_ref: "main", run_eval: true }
    secrets: { FITOUT_SIGNING_KEY: ${{ secrets.FITOUT_SIGNING_KEY }} }

  ci-gate:
    name: CI Gate
    needs: [fitout-ci]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env:
          RES_FITOUT: ${{ needs.fitout-ci.result }}
        run: |
          set -euo pipefail
          [[ "${RES_FITOUT}" == "success" || "${RES_FITOUT}" == "skipped" ]] || exit 1
```

### 5.2 完整 Inputs / Secrets 契约

| 参数 / Secret | 类型 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- |
| `with.fitout_slug` | `string` | `""` | 可选；传值时强校验与 `fitout.json` / `fdbase-extension.json` 的 `slug` 严格一致，留空自动读取 `fitout.json` |
| `with.bundle_dir` | `string` | `"."` | 可选；Fit-Out 包在仓库内的相对子目录（单包仓默认 `"."`，`fdbase/fitouts` Monorepo 传 `"fitout-law-firm"` 等） |
| `with.core_ref` | `string` | `"main"` | 拉取 `fdbase/fdbase` 编译 `fdbase-conformance` 与 `fdbase` CLI 的分支、Tag 或 Commit SHA |
| `with.run_eval` | `boolean` | `true` | 当仓库存在 `evals/*.yaml`（或 `*.yml`）时执行 `fdbase eval run` |
| `with.pack_release` | `boolean` | `false` | 设为 `true` 时在非 Tag 分支也产出 `<slug>-<ver>.fdbpkg` + `SHA256SUMS.txt` Artifact（`v*` Tag 自动触发并发布 Release） |
| `secrets.FITOUT_SIGNING_KEY` | `secret` | 可选 | Base64 编码的 Ed25519 私钥（64 字节私钥或 32 字节种子）；配置后强制 `--require-signature` 验签，未配置则打包未签名确定性归档并发出 Warning |

> **最小权限说明**：调用方工作流顶层保持 `permissions: { contents: read }`，仅在调用 `reusable-fitout-ci.yml` 的 Job 上声明 `permissions: { contents: write }`（用于 `v*` Tag 发布 GitHub Release）。若仓库启用分支 Ruleset，建议额外追加标准 5 行 `CI Gate` 聚合 Job（`needs: [fitout-ci]`、`if: always()`）供 Ruleset 稳定绑定。

---

## 6. 分支保护推荐配置 / Recommended Branch Ruleset

在仓库 `Settings → Rules → Rulesets` 为 `main` 启用最小确定性保护：
- 禁止删除 `main` (`deletion`)、禁止强推 (`non_fast_forward`)
- Required status checks：仅绑定 **`CI Gate`**（严禁绑定 `AI Independent Audit` 或内部细粒度 Job 名）
