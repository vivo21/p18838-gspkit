# 来源与授权说明（SOURCES）

## 1. 来源与原创声明

- 本题包（`TASK.md`、`trajectory.md`、`workspace/` 初始工程、参考解、第二实现、规避实现、`verifier/` 32 例）为**为本单专门编写的原创基准题**，场景为虚构的药店 GSP 质量管理系统，不来自任何真实企业系统。
- 题包的初始工程、参考解与验收器均为同一交付方编写；验收器与实现分离，只通过 TASK.md 定义的公开 HTTP 契约与审计表约束断言，不导入候选新增模型名（初始保留模型 `User`/`Supplier`/`Product`/`Certificate` 与审计表 `gsp_auditlog` 在 TASK.md 中明确要求保留）。
- 第二正确实现（`alt-ref`）与参考解（`solution-ref`）内部实现不同（状态机转移表 + 对照条件更新 vs 状态机过程式实现），用于证明验收器不只认一种实现。

## 2. 合成数据

- `seed_gsp` 使用固定随机种子 `SEED=20261227`，全部为程序合成数据：4 名合成人员、60 家供应商、300 个品种、800 张证照；参考解/第二实现另生成 500 条首营/变更审批与 300 张采购单。
- 供应商名称、品种名称、批准文号、证照编号均为“合成”前缀的虚构值，不含真实企业名称、真实统一社会信用代码/许可证号、真实人员或客户信息；不含有效凭证、API key 或生产数据。
- 测试用例中的名称（合成供应商甲/乙…、合成品种…）同样为虚构值。

## 3. 依赖与许可证

首轮实测环境（Python 3.10.11）：

| 依赖 | 实测版本 | 许可证 |
|---|---|---|
| Django | 5.1.15 | BSD-3-Clause |
| psycopg（psycopg 3） | 3.3.11 | LGPL-3.0-only |
| pytest | 9.2.0 | MIT |
| pytest-django | 4.11.1 | BSD-3-Clause |
| PostgreSQL | 17.6（本机服务） | PostgreSQL License |

### 3.1 离线 wheelhouse（订单消息 #6219，CPython 3.13 x86_64）

`wheelhouse/` 中的 wheel 为从 PyPI 直接下载、未修改的第三方发行包；许可证取自各 wheel 的 `METADATA`。仓库自身 MIT `LICENSE` 不改变第三方许可证；各 wheel 的许可证元数据随 wheel 一并分发。

| 发行包 | 固定版本 | 许可证 |
|---|---|---|
| Django | 5.1.15 | BSD-3-Clause |
| asgiref | 3.14.0 | BSD-3-Clause |
| sqlparse | 0.6.1 | BSD |
| psycopg | 3.3.11 | LGPL-3.0-only |
| psycopg-binary | 3.3.11 | LGPL-3.0-only |
| pytest | 8.4.2 | MIT |
| pytest-django | 4.11.1 | BSD-3-Clause |
| iniconfig | 2.3.1 | MIT |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pluggy | 1.7.0 | MIT |
| pygments | 2.21.1 | BSD-2-Clause |
| colorama | 0.4.6 | BSD |
| tzdata | 2026.6 | Apache-2.0 |
| PostgreSQL（外部前置，不在 wheelhouse） | 17.6 | PostgreSQL License |

> 说明：投标 AC5 概括写“Django、psycopg、pytest、pytest-django 许可证（BSD 与 MIT）”；按实际 wheel 元数据，psycopg / psycopg-binary 为 **LGPL-3.0-only**（不是 BSD/MIT），其余为上表所列。此处按实际许可证如实列示。Playwright 在投标中标为“可选”，未被工程或 verifier 导入，未纳入 wheelhouse；PostgreSQL 17.6 服务端为外部前置。

> 以上实测版本由本机 `import` / 查询得到；首轮依赖通过 `workspace/requirements.txt` 安装或使用环境已有包；#6219 起离线安装使用 `wheelhouse/requirements.lock.txt` 的精确版本与 `wheelhouse/SHA256SUMS` 校验值。

## 4. 授权范围

- 本仓库内容授权用于：AI 模型训练与评测、复制、改写加工、再分发与在评测平台内使用。
- 数据库连接口令通过环境变量传入，仓库内不包含任何真实口令；测试记录中的本地口令均未写入仓库或证据。
- 仓库不包含 ClawHunt API key、GitHub token 或任何线上凭证；平台凭证只存在于平台侧与本机受保护环境。`wheelhouse/` 仅含第三方公开 wheel 与其校验值，不含任何凭证。

## 5. 范围边界（投标原文）

不含药监平台对接、电子签章与真实企业证照；到期与预警由可注入时钟驱动；超出范围另议。
