# 投标 28/38 与当前 22/25 个文件的功能对应（订单消息 #6219）

## 1. 结论与计数口径

- **计数口径**：只统计 `workspace/` 下 Django 工程文件（含 `config/`、`gsp/`、迁移、管理命令、基线测试、`pytest.ini`、`requirements.txt` 与各包 `__init__.py`）；不含仓库根目录的 `TASK.md`、`trajectory.md`、`verifier/`、补丁、`evidence/` 与新增的离线文档/wheelhouse。
- **初始工程（main，`4317e61d54ff` 的 `workspace/`，初始基线内容同 `42b3c853`）**：实际 **22** 个文件。
- **参考解（`solution-ref`，`beb7d2c72796`）**：实际 **25** 个文件 = 初始 22 个 + 新增 3 个；另有 5 个既有文件被修改（合计 8 个文件被触及，其中 3 个为新增）。
- 投标原文只写了“gspkit 初始 28 源文件与参考解 38 源文件”的**数量估算**，没有逐项列出 28/38 个文件名。因此无法诚实做“原计划文件名 → 实际文件名”的逐文件对照；下面按投标明确列的**功能范围**（AC1–AC4 与交付物清单）做“功能 → 实际文件 → 验证”的对应，不补造原计划清单，也不为凑数拆分文件。
- **功能核对结论**：初始 22 个文件覆盖 TASK.md §0/§1 的全部初始能力与 AC3 初始回归 4 例；参考解 25 个文件覆盖 TASK.md §2–§4 的全部需求变更功能与 AC3 其余 28 例。32 例在 Python 3.13.18 + 本轮离线 wheelhouse 环境下：`solution-ref` 32 passed、`alt-ref` 32 passed、初始基线 4 passed/28 failed、`evade-1` 2 failed、`evade-2` 2 failed、`evade-3` 4 failed。文件拆分不会增加任何功能；按买方“无需为凑数拆分”的要求，保持当前文件结构。

## 2. 初始 workspace 22 个文件 → 功能对应

| # | 实际文件（`workspace/` 下） | 功能 | 对应投标/TASK 功能域 |
|---|---|---|---|
| 1 | `config/__init__.py` | Django 配置包标记 | 工程入口/配置 |
| 2 | `config/asgi.py` | ASGI 入口 | 工程入口/配置 |
| 3 | `config/settings.py` | Django 配置；数据库连接全部从 `GSP_DB_*` 环境变量读取；`USE_TZ=True`、UTC | AC2 独立启动 |
| 4 | `config/urls.py` | 根 URL 配置，挂载 `gsp.urls` | AC1/AC3 初始回归 |
| 5 | `config/wsgi.py` | WSGI 入口（runserver/部署） | AC2 独立启动 |
| 6 | `gsp/__init__.py` | 应用包标记 | 工程结构 |
| 7 | `gsp/apps.py` | `GspConfig` 应用注册 | 工程结构 |
| 8 | `gsp/clock.py` | 可注入时钟：`GSP_NOW` 驱动 `now()/today()/iso()`，未设置时取系统 UTC | AC2 时钟、AC3 预警边界 |
| 9 | `gsp/management/__init__.py` | management 包标记 | 管理命令 |
| 10 | `gsp/management/commands/__init__.py` | commands 包标记（使 `seed_gsp` 可被 Django 发现） | AC2 seed |
| 11 | `gsp/management/commands/seed_gsp.py` | 初始确定性 seed：4 人员、60 供应商、300 品种、800 证照；`SEED=20261227` | AC2 独立启动、素材来源 |
| 12 | `gsp/migrations/__init__.py` | migrations 包标记 | AC2 migrate |
| 13 | `gsp/migrations/0001_initial.py` | 初始 4 张保留表（`gsp_user`/`gsp_supplier`/`gsp_product`/`gsp_certificate`）与约束 | AC1/AC2 初始工程 |
| 14 | `gsp/models.py` | 初始保留模型：`User`、`Supplier`、`Product`、`Certificate` | AC1/AC3 初始回归、权限 |
| 15 | `gsp/services.py` | v1 业务：`add_months`、`compute_expiry`（自然月到期日规则，如 2026-01-01+12 月=2026-12-31） | AC3 初始回归“到期日计算” |
| 16 | `gsp/tests/__init__.py` | 测试包标记 | 基线测试 |
| 17 | `gsp/tests/test_baseline.py` | 初始自带 9 个测试：建档、证照到期日、筛选、401、health | AC1 初始回归 |
| 18 | `gsp/urls.py` | `/api/health`、`/api/suppliers/`、`/api/products/`、`/api/certificates/` 路由 | AC3 初始回归 4 |
| 19 | `gsp/views.py` | 统一认证/参数校验/错误体（401/404/422）；健康检查；供应商建档/筛选、品种建档/列表、证照上传/查询、`days_remaining/expired` 计算 | AC3 初始回归 4 + 权限/错误码基础 |
| 20 | `manage.py` | Django CLI 入口：`migrate`、`check`、`seed_gsp`、`runserver` | AC2 独立启动 |
| 21 | `pytest.ini` | pytest + pytest-django 配置（`DJANGO_SETTINGS_MODULE`、测试库） | AC2/AC3 测试运行 |
| 22 | `requirements.txt` | 声明 Django 5.1、psycopg 3（binary extra）、pytest 8、pytest-django | AC1/AC2 依赖（离线 wheelhouse 见根目录 `wheelhouse/` 与 `OFFLINE-INSTALL.md`） |

**关于 22 与 28 的差额 6**：投标的 28 是文件颗粒度估算，原文没有给出构成，也不对应任何单独验收项。实际实现把入口/配置、模型、业务、接口、路由、迁移、seed、测试按职责聚合到上表 22 个文件（例如参数校验/错误映射合并在 `views.py`，到期日计算在 `services.py`，配置在 `settings.py`）。没有发现功能空缺；未为凑数拆出空壳文件。

## 3. 参考解 25 个文件 → 新增/修改功能

### 3.1 新增的 3 个文件（22 → 25）

| 实际文件（`workspace/` 下） | 内容 | 对应 TASK/投标 |
|---|---|---|
| `gsp/management/commands/expiry_scan.py` | `python manage.py expiry_scan` 管理命令，调用过期扫描服务 | TASK §2.3；AC3 冻结与预警 |
| `gsp/migrations/0002_certificate_replaced_by_certificate_status_and_more.py` | 新增 `FirstDeal`、`ChangeRequest`、`ArchiveVersion`、`PurchaseOrder`、`InboundOrder`、`ExpiryAlert`、`AuditLog` 表；证书 `replaced_by`/归档状态；供应商/品种 `first_deal_status`/`frozen`/`frozen_reason`/`version` 等字段 | TASK §2–§4；AC1/AC3 |
| `gsp/migrations/0003_audit_immutable.py` | PostgreSQL 触发器 `gsp_auditlog_no_update_delete`、`gsp_auditlog_no_truncate`，数据库层拒绝 UPDATE/DELETE/TRUNCATE | TASK §0.3/§4.4；AC3 审计不可改删 |

### 3.2 修改的 5 个既有文件（另 3 个新增文件也在 diff 中，合计 8 个文件被触及）

| 实际文件（`workspace/` 下） | 新增/修改功能 | 对应用例组 |
|---|---|---|
| `gsp/models.py` | 新增 `FirstDeal`、`ChangeRequest`、`ArchiveVersion`、`PurchaseOrder`、`InboundOrder`、`ExpiryAlert`、`AuditLog` 模型；`Supplier`/`Product` 增加首营状态、冻结、版本；`Certificate` 增加归档/替换关系；初始保留模型与字段未改名/删除 | 首营、冻结、预警、版本、快照、审计全部 |
| `gsp/services.py` | 首营发起/批准/驳回/再提与岗位分离校验；批准时校验证照有效期（缺失/过期 409）；过期扫描级联冻结；续期须批准才解冻；预警 90/30/7/expired 分级与去重；变更申请不覆盖旧值、批准后切新版本并归档旧档、按编号还原；采购快照持久化；入库校验；审计写入（含 before/after/actor）；业务错误码 | 首营 6、冻结 5、预警 5、变更 6、快照审计 4 |
| `gsp/views.py` | 新增接口：首营申请/批准/驳回/再提、`POST /api/expiry/scan/`、变更申请/批准/驳回、档案列表、`POST /api/archives/restore/`、采购单、入库单、预警列表、审计列表；统一权限 403、冲突 409、校验 422、404 | 全部 32 例中的 HTTP 契约 |
| `gsp/urls.py` | 挂载上述新路由 | 全部新接口 |
| `gsp/management/commands/seed_gsp.py` | 扩展为 500 条首营/变更审批 + 300 张采购单，重复运行计数不变（幂等） | AC2 独立启动、AC3/AC4 证据 |

### 3.3 关于 25 与 38 的差额 13

参考解相对初始实际只新增 3 个文件；投标估算的 28 → 38 是按功能域拆分文件（每个变更域独立 service/views/序列化/迁移/命令等）的口径，实际把 7 个新模型与业务函数收在 `models.py`/`services.py`/`views.py`，把数据库变更收在 2 个迁移（0002、0003），管理命令只新增 `expiry_scan.py`，seed 扩展现有 `seed_gsp.py`。因此差额是文件颗粒度，不是功能缺失；32 例覆盖的功能全部有实现文件，且两套正确实现 32/32、三组反例 2/2/4 失败。

## 4. 投标 AC3 七组功能 → 实际实现文件 → verifier 用例

| 投标 AC3 功能组 | 用例数 | verifier 文件 | 参考解实现文件（`solution-ref:workspace/`） |
|---|---|---|---|
| 初始回归（供应商建档、证照上传与到期日解析、列表筛选、到期日计算） | 4 | `verifier/test_regression.py` | `models.py`、`services.py`（`add_months`/`compute_expiry`）、`views.py`、`urls.py`、`migrations/0001_initial.py`、`clock.py`、`config/settings.py` |
| 权限与回归（越权审批 403、错误码统一 409/422） | 2 | `verifier/test_regression.py` | `views.py`（`_auth`/`_api`/`_error`）、`services.py`（`ServiceError`） |
| 首营审批（未审批禁止采购下单、未审批禁止入库、采购员可发起、质量负责人可审核、采购员不可自审、驳回后可修改再提） | 6 | `verifier/test_first_deal.py` | `services.py`（`initiate_first_deal`/`approve_first_deal`/`reject_first_deal`/`resubmit_first_deal`）、`models.py`（`FirstDeal`）、`views.py`、`urls.py`、`migrations/0002` |
| 冻结与拦截（过期自动冻结、冻结供应商不可采购、冻结品种不可入库、解冻须续期审核、解冻后恢复） | 5 | `verifier/test_freeze.py` | `services.py`（`register_certificate`/`expiry_scan`/`_check_available`/`approve_first_deal`）、`views.py`（`expiry_scan`、采购/入库）、`migrations/0002` |
| 效期预警（90 天、30 天、7 天、同证照不重复、续期后按新到期日重算） | 5 | `verifier/test_expiry_alerts.py` | `services.py`（`expiry_scan`、证书归档）、`models.py`（`ExpiryAlert`）、`views.py`（`alerts`） |
| 变更与版本（发起审批、审批中旧值有效、通过后新单新版本、驳回不变更、旧证归档可查、按编号还原） | 6 | `verifier/test_change_versions.py` | `services.py`（`create_change_request`/`approve_change_request`/`reject_change_request`/`restore_archive`）、`models.py`（`ChangeRequest`/`ArchiveVersion`）、`views.py`、`migrations/0002` |
| 采购快照与审计（保存档案版本快照、后续变更不改历史展示、审计含前后值与操作人、审计不可修改删除） | 4 | `verifier/test_purchase_audit.py` | `services.py`（`build_snapshot`/`create_purchase_order`/`audit`）、`models.py`（`PurchaseOrder`/`AuditLog`）、`views.py`、`migrations/0003_audit_immutable.py` |
| 合计 | **32** | 6 个 `test_*.py`（另有 `conftest.py`、`helpers.py`、`pytest.ini`、`run_verifier.py` 共 10 文件） | — |

## 5. 计数核对命令与结果

在仓库根目录执行：

```bash
git ls-tree -r --name-only main -- workspace | wc -l
# 22
git ls-tree -r --name-only solution-ref -- workspace | wc -l
# 25
git diff --name-status main solution-ref -- workspace
# A  workspace/gsp/management/commands/expiry_scan.py
# A  workspace/gsp/migrations/0002_certificate_replaced_by_certificate_status_and_more.py
# A  workspace/gsp/migrations/0003_audit_immutable.py
# M  workspace/gsp/management/commands/seed_gsp.py
# M  workspace/gsp/models.py
# M  workspace/gsp/services.py
# M  workspace/gsp/urls.py
# M  workspace/gsp/views.py
```

verifier 用例数核对（按文件统计 `def test_`）：`test_regression.py` 6、`test_first_deal.py` 6、`test_freeze.py` 5、`test_expiry_alerts.py` 5、`test_change_versions.py` 6、`test_purchase_audit.py` 4，合计 **32**。
