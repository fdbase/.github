# FDBase Commercial Licensing Guide / FDBase 商业授权说明

> **版权与商标归属主体（Licensor）**：**宁波星核创智科技有限公司**（Ningbo Xinghe Chuangzhi Technology Co., Ltd.）  
> **严格适用范围（Strict Scope）**：本商业授权附加条款**仅适用于**仓库根目录 `LICENSE` 明确声明为 **`FDBase Open Source License`** 的 4 座核心与客户端仓库：`fdbase/fdbase`（除纯 Apache-2.0 豁免目录外的服务端与 Web 控制台）、`fdbase/desktop`（桌面客户端与边缘运行时）、`fdbase/ios`（iOS 原生客户端）、`fdbase/android`（Android 原生客户端）。  
> **纯 Apache-2.0 生态零传染豁免（Pure Apache-2.0 Ecosystem Exemption）**：凡仓库根目录 `LICENSE` 声明为标准 **`Apache License, Version 2.0`** 的基础引擎与生态仓库（`fdbase/open-office-kit`、`fdbase/workspace-suite`、`fdbase/plugins`、`fdbase/templates`、`fdbase/registry`、`fdbase/.github` 以及 `fdbase/fdbase` 下的 `server/pkg/extsdk`、`sdk/ts`、`sdk/python` 与 `plugins/*` 参考样例），**100% 适用纯正 Apache-2.0 开源协议，不受本文件任何商业附加条款约束**。（本文件存放于 `docs/COMMERCIAL_LICENSE.md` 而非仓库根目录，确保绝不通过 GitHub 默认社区健康文件向纯 Apache-2.0 仓库投射歧义。）  
> **官方授权联系**：`business@fdbase.com` · `https://fdbase.com`

---

## 一、大白话边界对照表（免费 vs 商业授权）

FDBase 核心与客户端仓采用与 Dify / FastGPT 同源的 **「改良版 Apache-2.0（FDBase Open Source License）」** 架构：让个人与单一企业内部免费、安心地使用全部核心开源能力，同时保留品牌标识、多租户 SaaS 与竞品/OEM 转售的商业授权边界；而扩展 SDK、基础办公引擎与官方插件仓全部保持 **100% 纯 Apache-2.0** 零传染。

| 使用场景 | 开源版是否免费允许 | 详细说明 |
| :--- | :---: | :--- |
| 个人学习、研究、评估、本地部署 | **免费允许** | 无用户数、无功能时限限制 |
| **单一企业/组织内部私有化部署自用** | **免费允许** | 不限公司规模、内部员工数、部门数与 Space 空间数，须保留官方品牌与版权标识 |
| **第三方开发者 / 实施机构为单一甲方提供部署、二开、行业定制与技术咨询** | **免费允许** | 鼓励 FDE、独立顾问与实施团队收取实施/定制/维护服务费，须在官方 UI 中保留 `FDBase` / `Powered by FDBase` 标识 |
| **基于官方纯 Apache-2.0 SDK / 引擎库（`pkg/extsdk`、`sdk/*`、`open-office-kit`、`workspace-suite`、`plugins`）开发独立插件、连接器、行业模板或外部应用** | **免费允许** | SDK、办公引擎库与生态扩展采用纯 **Apache-2.0**，开发者可自由开源或闭源商用，零传染 |
| **纯无头模式（Headless）调用 OpenAPI 3.1 / MCP / OSDK 接入完全自研前端** | **免费允许（单租户）** | 不使用官方 `web/` / 桌面端 / 移动端界面时，豁免前端 Logo 标识条款；仍须遵守单租户及禁竞品转售条款 |
| **去除、隐藏或替换 `FDBase` Logo / `Powered by FDBase` 标识（商业白标）** | **须购买商业授权** | 包括自定义移除登录页、页脚、关于页或官方客户端中的 FDBase 品牌与版权信息 |
| **多租户 SaaS / 商业云托管服务** | **须购买商业授权** | 核心开源版定位于单企业私有化（单一 Organization 边界），禁止向多个独立外部组织提供托管或按账号/租户收费的在线服务 |
| **更名/重新打包为通用 AI 底座、低代码平台或 OEM 软硬件一体机对外转售** | **须购买商业授权** | 防止未经授权的竞品化套壳分发与 OEM 商业销售 |

---

## 二、全组织仓库协议分层总览

| 仓库 / 目录 | 协议类型 | 说明 |
| :--- | :--- | :--- |
| `fdbase/fdbase`（核心服务端与 Web 控制台） | **FDBase Open Source License** | Apache-2.0 + 商业附加条款 |
| `fdbase/desktop`（桌面客户端与 Rust Edge） | **FDBase Open Source License** | Apache-2.0 + 商业附加条款 |
| `fdbase/ios`（iOS 原生客户端） | **FDBase Open Source License** | Apache-2.0 + 商业附加条款 |
| `fdbase/android`（Android 原生客户端） | **FDBase Open Source License** | Apache-2.0 + 商业附加条款 |
| `fdbase/fdbase` 下的 `server/pkg/extsdk`、`sdk/ts`、`sdk/python`、`plugins/*` | **纯 Apache-2.0** | 生态扩展 SDK 与参考样例，允许任意开源或闭源商用扩展 |
| `fdbase/open-office-kit`、`fdbase/workspace-suite`、`fdbase/plugins`、`fdbase/templates`、`fdbase/registry`、`fdbase/.github` | **纯 Apache-2.0** | 宿主无关办公基础引擎、协同办公边车套件、官方插件、示范模板与签名索引源（不受任何商业附加条款约束） |
| `fdbase/site`（官网与品牌资产）及 `fdbase/fitout-*`（商业行业精装私有仓） | **All Rights Reserved / Proprietary** | 宁波星核创智科技有限公司保留所有权利 |

---

## 三、如何获取商业授权（Commercial License）

如需以下任意商业授权或企业级服务，请联系 **宁波星核创智科技有限公司**：

1. **商业白标授权（White-Label License）**：合法移除或完全替换 Web 端、桌面端与移动端中的 FDBase 品牌与版权标识；
2. **多租户 SaaS / OEM / 转售授权**：面向多外部组织提供云托管服务、嵌入自有商业软件平台或打包 OEM 软硬件一体机销售；
3. **企业级商业行业精装包（`.fdbpkg`）与原厂定制交付**：深度垂直行业解决方案包、重型企业 ERP 连接器与原厂 SLA 维保支持。

- **商务联系邮箱**：`business@fdbase.com`
- **官方网站**：`https://fdbase.com`
- **法律主体**：宁波星核创智科技有限公司（Ningbo Xinghe Chuangzhi Technology Co., Ltd.）

---

## English Summary

**Strict Scope**: The **FDBase Open Source License** (Apache License 2.0 with Additional Conditions) applies **only** to repositories whose local `LICENSE` explicitly declares it: `fdbase/fdbase` (excluding pure Apache-2.0 SDK and reference plugin subdirectories), `fdbase/desktop`, `fdbase/ios`, and `fdbase/android`. All pure **Apache-2.0** ecosystem repositories (`fdbase/open-office-kit`, `fdbase/workspace-suite`, `fdbase/plugins`, `fdbase/templates`, `fdbase/registry`, `fdbase/.github`, and `server/pkg/extsdk`, `sdk/ts`, `sdk/python`, `plugins/*`) are governed solely by the standard Apache License, Version 2.0 with **zero additional commercial restrictions**.

- **Free to use**: Personal use, single-organization internal enterprise self-hosting (unlimited internal users/Spaces), single-client deployment & consulting services (with official branding preserved), headless API usage without official frontends (single-tenant), and building open-source or proprietary software/extensions on top of our pure **Apache-2.0** SDKs and engine kits.
- **Commercial license required** (for `FDBase Open Source License` repositories): Removing or altering `FDBase` / `Powered by FDBase` branding in official UIs (white-labeling), operating multi-tenant SaaS or hosted cloud services for multiple independent organizations, or repackaging/reselling FDBase as a competitive platform or OEM appliance.

Contact `business@fdbase.com` for commercial licensing inquiries.
