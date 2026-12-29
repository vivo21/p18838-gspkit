# ClawHunt #18838 / `p18838-gspkit` verifier 独立技术复核报告（raw）

- 复核者代号：**Independent-AI-Reviewer-18838-01**
- 复核者身份：**AI 独立技术复核者，不是人类工程师**。本报告不能替代真人工程师签字、雇主的独立审查或平台独立审查；本报告未伪造任何真人姓名、签名、雇主或资质。
- 复核时间快照：2026-12-30（Asia/Shanghai）
- 复核对象：`<repo>`，main HEAD `4317e61d54ff5f17c04473f2e59b82f55608751a`
- 被复核 verifier：git tree `7d8731c22a563eff8c12594bdaa3c99c17ab060f`，共 10 个受控文件、32 个用例
- 六个工作树核验：`wt-main` 4317e61、`wt-solution-ref` beb7d2c、`wt-alt-ref` c334641、`wt-evade-1` 5c9ada7、`wt-evade-2` be47def、`wt-evade-3` 689b2eb；六个 `verifier/` 树与交付仓库 `main:verifier` 均为 `7d8731c22a563eff8c12594bdaa3c99c17ab060f`
- 执行顺序：先独立阅读 `TASK.md` 与 `verifier/` 全部 10 个文件并自行计数，之后才阅读 `EVIDENCE.md`、`SELF-CHECK.md` 做核对。
- 文件写入声明：本复核只向指定路径写入本报告这一份交付文件；未修改交付仓库中任何源代码、测试或文档（包括 `verifier/`）。运行 pytest 仅使用临时测试库及可能被忽略的 Python 缓存。复核前后六个 `wt-*` 的 `git status --short` 均为空，`verifier/` 无 tracked 改动。
- 工作树快照说明：复核期间，交付仓库主工作树出现并发产生的未提交改动及未跟踪文件（例如 `README.md`、`EVIDENCE.md`、`SELF-CHECK.md` 的修改，以及 py313 证据、`wheelhouse/` 等）；这些不是本复核写入，也不作为本报告依据。本报告结论只绑定 main commit `4317e61` 与上列六个分支持久 commit。

---

## 1. 独立文件清点与 AC3 七组计数

`verifier/` 下受控文件正好 10 个：`pytest.ini`、`conftest.py`、`helpers.py`、`run_verifier.py`，以及 6 个 `test_*.py`。测试函数合计 32 个。归组按投标 AC3 的七组口径；其中 `test_regression.py` 的 6 个用例拆成“初始回归 4”和“权限与回归 2”。

| AC3 组 | 文件 | 本次独立计数 |
|---|---|---:|
| 初始回归 | `verifier/test_regression.py`（前 4 个） | 4 |
| 首营审批 | `verifier/test_first_deal.py` | 6 |
| 冻结与拦截 | `verifier/test_freeze.py` | 5 |
| 效期预警 | `verifier/test_expiry_alerts.py` | 5 |
| 变更与版本 | `verifier/test_change_versions.py` | 6 |
| 采购快照与审计 | `verifier/test_purchase_audit.py` | 4 |
| 权限与回归 | `verifier/test_regression.py`（后 2 个） | 2 |
| **合计** | **6 个测试文件** | **32** |

按文件统计：`test_regression.py` 6、`test_first_deal.py` 6、`test_freeze.py` 5、`test_expiry_alerts.py` 5、`test_change_versions.py` 6、`test_purchase_audit.py` 4。`run_verifier.py` 实际执行 pytest 得到 32 个用例；pytest 汇总行与此一致。

用例名（按组，含定义行）：

- **初始回归 4**（`test_regression.py`）：`test_regression_supplier_create`（L13）、`test_regression_certificate_upload_and_expiry_parse`（L34）、`test_regression_supplier_list_filter`（L55）、`test_regression_expiry_date_calculation`（L71）。
- **首营审批 6**（`test_first_deal.py`）：`test_unapproved_supplier_blocks_purchase_order`（L13）、`test_unapproved_product_blocks_inbound`（L56）、`test_purchaser_can_initiate_first_deal`（L86）、`test_quality_can_approve_valid_certificate`（L113）、`test_purchaser_cannot_self_approve`（L141）、`test_rejected_application_can_be_modified_and_resubmitted`（L165）。
- **冻结与拦截 5**（`test_freeze.py`）：`test_expired_certificate_freezes_supplier_and_products`（L17）、`test_frozen_supplier_blocks_purchase_order`（L53）、`test_frozen_product_blocks_inbound`（L75）、`test_unfreeze_requires_renewal_approval`（L99）、`test_unfreeze_restores_purchase_and_inbound`（L151）。
- **效期预警 5**（`test_expiry_alerts.py`）：`test_alert_90_days_before_expiry`（L31）、`test_alert_30_days_escalation`（L43）、`test_alert_7_days_urgent`（L55）、`test_duplicate_scan_does_not_duplicate_alert`（L64）、`test_renewal_recalculates_alerts_by_new_expiry`（L75）。
- **变更与版本 6**（`test_change_versions.py`）：`test_key_field_change_creates_pending_request`（L18）、`test_pending_change_keeps_old_value`（L54）、`test_approved_change_uses_new_version_for_new_orders`（L87）、`test_rejected_change_leaves_target_unchanged`（L138）、`test_archived_certificate_is_queryable`（L166）、`test_restore_archive_version_by_number`（L210）。
- **采购快照与审计 4**（`test_purchase_audit.py`）：`test_purchase_order_stores_archive_version_snapshot`（L19）、`test_later_change_does_not_alter_historical_order_display`（L65）、`test_audit_records_before_after_and_actor`（L105）、`test_audit_is_immutable`（L141）。
- **权限与回归 2**（`test_regression.py`）：`test_permission_cross_role_approval_forbidden`（L105）、`test_error_codes_409_and_422`（L142）。

---

## 2. 是否为独立 oracle：结论为“是”

### 2.1 期望值来源

期望值来自 `TASK.md` 的公开契约、固定日期/字面值和测试自己通过公开 HTTP 创建的输入，不是从候选实现内部状态推导或回读生成的：

- 供应商/品种/证照/首营/变更/采购/入库数据全部经公开 HTTP 端点创建，辅助函数只在 `api_post(...)` 返回后断言 `201`（`verifier/helpers.py:20-74`、`:112-186`）；没有调用候选的服务函数或导入候选新增模型。
- 固定时钟与日期是手写字面值：`BASE_NOW = 2026-03-01T00:00:00+00:00`、`DEFAULT_EXPIRY = 2027-03-01`、`DEFAULT_ISSUED = 2026-01-01`（`verifier/helpers.py:4-6`）。
- 初始回归的到期日期望是手写字面值：`2026-01-01 + 12 月 = 2026-12-31`、`2025-02-28 + 12 月 = 2026-02-27`（`verifier/test_regression.py:86`、`:102`）；剩余天数按 `BASE_NOW.date()` 与字面到期日计算（`:51`、`:87`）。
- 预警边界是手写日期与级别：90 天用 `2026-04-01` 至 `2026-06-30`（`verifier/test_expiry_alerts.py:31-40`）；91 天不预警、30 天得到 `"30"`（`:43-52`）；7 天得到 `"7"`（`:55-61`）。
- 版本链、还原结果与审计前后值是契约字面期望：如 `[(1,"active")]`、`[(1,"archived"),(2,"active")]`、还原后 `[(1,"archived"),(2,"archived"),(3,"active")]`（`verifier/test_change_versions.py:42`、`:106`、`:234-238`）；`before.name` 是旧名、`after.name` 是新名（`verifier/test_purchase_audit.py:131-134`）。
- 采购快照断言测试自己下单时的名称、版本、证照号与到期日，而非从候选当前档案反推（`verifier/test_purchase_audit.py:29-37`、`:60-62`、`:89-93`）。
- 响应中的数字 ID 只是不透明主键，用于串联后续公开请求；它们来自 API，但期望的业务结果并不由这些 ID 或候选代码生成。

### 2.2 只依赖 TASK 明确保留的模型/表与公开接口

- `verifier/conftest.py:53-65` 仅导入并使用保留模型 `User` 来创建测试人员；`User` 在 `main` 的 `workspace/gsp/models.py:5` 已存在，对应 TASK 明确保留的 `gsp_user`。
- `verifier/test_regression.py:55-60` 仅导入保留模型 `Supplier` 并用其 `status` 字段置 `inactive`；`Supplier` 在 `workspace/gsp/models.py:23`、`status` 在 `:29` 已存在，对应 TASK 第 0.3 节明确保留的 `gsp_supplier` 及其 `status` 字段。
- `verifier/test_purchase_audit.py:141-177` 直接使用原始 SQL 访问表 `gsp_auditlog`；该表名和“由数据库层拒绝 UPDATE/DELETE/TRUNCATE”正是 TASK 第 0.3 节、第 4.4 节明确要求的（见 `TASK.md:47`、`:177`）。这是合同指定的表，不是候选新增模型名。
- 对 `verifier/*.py` 检索候选新增模型类名 `FirstDeal|ChangeRequest|ArchiveVersion|PurchaseOrder|InboundOrder|ExpiryAlert|AuditLog`：无匹配。verifier 只依赖 `gsp_auditlog` 表和保留模型名。
- 其余受测端点均属于 TASK 明示的公开 HTTP 契约：`/api/suppliers/`、`/api/products/`、`/api/certificates/`、`/api/first-deals/`、`/api/purchase-orders/`、`/api/inbounds/`、`/api/expiry/scan/`、`/api/alerts/`、`/api/change-requests/`、`/api/archives/`、`/api/archives/restore/`、`/api/audits/`，均无候选内部 URL。

### 2.3 可注入时钟

- `verifier/conftest.py:34-39` 通过 autouse fixture 将 `GSP_NOW` 设置为 `BASE_NOW`；`verifier/conftest.py:41-50` 提供 `set_now`，在单个用例内部动态改 `GSP_NOW`。
- 例如 `test_expiry_alerts.py:45-48` 先拨到 91 天再拨到 30 天，`test_freeze.py:26-31` 先到期日当天再拨到次日，说明用例期望候选在每次请求时读取注入时钟，而不是启动时缓存。这符合 TASK 第 0.1 节 `gsp.clock.now()/today()` 的公开约定；本次运行也证明两个正确实现均随环境变量动态变化。

### 2.4 Oracle 独立性结论

**成立。** 期望值不是候选实现自生成；除保留的 `User`/`Supplier` 模型与指定审计表外，verifier 不导入候选新增模型名，也不依赖候选新增服务/内部函数。轻微耦合是：为测试列表筛选，`test_regression.py:56-60` 直接用保留 `Supplier` 的 ORM 改状态，而不是经 HTTP；为创建测试用户，`conftest.py:58-63` 直接用保留 `User` 模型。二者均在 TASK 保留模型/表的允许范围内，属于可接受的白盒辅助，不构成候选内部契约依赖。

---

## 3. 覆盖性判定

### 3.1 按要求项的覆盖情况

| 要求项 | 断言位置/方式 | 判定 |
|---|---|---|
| AC3 七组的功能与回归 | 第 1 节七组共 32 例；每组均有实际状态/字段/流程断言，不只是用例名占位 | 覆盖 |
| 正确性 | 状态码、目标字段、版本链、快照、审计前后值、冻结/解冻后采购入库状态均有断言 | 覆盖（见 3.2 的合同级残余缺口） |
| 权限 403 | 采购员审批首营 403（`test_first_deal.py:148-152`）、质量负责人审自己发起的首营 403（`:158-162`）、采购员越权批准首营 403（`test_regression.py:116-122`）、采购员越权批准变更 403（`test_regression.py:135-139`） | 核心越权/自审已覆盖；其他 403 路径未覆盖 |
| 错误码 409/422 | 409 断言 10 处、422 断言 2 处；覆盖未审批禁止采购/入库、过期证照审批、冻结拦截、重复待审首营、缺字段、未知变更字段等。示例：`test_first_deal.py:28,41,71,135`、`test_freeze.py:49,71,95,146`、`test_regression.py:144,154,168`、`test_change_versions.py:50` | HTTP 409/422 已覆盖；`error` 的精确 CODE 未断言 |
| 审计数据库层不可改删 | 原始 SQL `UPDATE`（`test_purchase_audit.py:152-162`）和 `DELETE`（`:164-171`）须抛 `DatabaseError`，并回查行值/行数不变（`:173-177`） | UPDATE/DELETE 覆盖；TRUNCATE 未覆盖 |
| 可注入时钟 90/30/7/过期边界 | 90 天（`test_expiry_alerts.py:31-40`）、91 天不预警（`:43-52`）、30 天（`:43-52`）、7 天（`:55-62`）、到期日当天不冻结（`test_freeze.py:26-29`）、到期次日冻结（`:31-42`）、过期续期证照审批被拒（`:137-148`） | 90/30/7 与过期边界已覆盖；0 日预警级别和 31/8 天边界未断言 |
| 采购快照与还原 | 下单快照包含供应商/品种名称、版本、证照清单（`test_purchase_audit.py:21-43`）；换证后历史采购单仍显示旧证（`:45-62`）；改名后历史单据显示旧名新单显示新名（`:65-102`）；按版本号还原供应商档案为追加新版本（`test_change_versions.py:210-239`） | 供应商路径已覆盖；产品变更/还原、快照字段完整度未覆盖 |

### 3.2 真实缺口（TASK 合同级；不推翻本次 AC3 32 例“通过”结论）

以下不是“用例名写了但断言为空”之类的承诺违背；它们是**32 例之外、TASK 明文有要求但没有断言的点**。如果平台要求 verifier 作为 TASK 全文的完备验收工具，应把它们当作待补强的覆盖缺陷；若只按投标 AC3 的 10 文件/32 例与区分度验收，则它们不阻断本次交付结论。

1. **审计表的 TRUNCATE 未断言（证据 TASK.md:47、:177）**  
   `test_audit_is_immutable` 只尝试 `UPDATE`/`DELETE`，没有 `TRUNCATE gsp_auditlog`。PostgreSQL 的行级 `BEFORE UPDATE OR DELETE` 触发器不会阻止 `TRUNCATE`；只实现行级触发器而漏掉 `BEFORE TRUNCATE` 的候选仍能通过 32 例。  
   补充事实：两份正确实现的迁移确有单独的 `BEFORE TRUNCATE` 触发器（`workspace/gsp/migrations/0003_audit_immutable.py:14-17`，solution-ref 与 alt-ref 共有该迁移），所以这是“verifier 防绕过能力缺口”，不是本次实测发现参考解违约。

2. **扫描响应计数与重复扫描的审计幂等未断言（TASK.md:110-115）**  
   `test_freeze.py:11-14` 与 `test_expiry_alerts.py:5-8` 的 `_scan` 只断言 HTTP 200 并返回 body，所有调用者都丢弃了 `alerts_created`/`suppliers_frozen`/`products_frozen`。重复扫描用例只查预警不重复（`test_expiry_alerts.py:64-72`），没有查冻结/解冻审计不重复写入。候选即使计数恒为 0、重复写 freeze 审计，也能通过这 32 例。  
   参考实现静态上有三个计数字段（solution-ref `gsp/services.py:671-673`；alt-ref 同类实现），但没有被 verifier 断言。

3. **`error` 的精确 CODE 未断言（TASK.md:35-39、:85、:102-104）**  
   14 处错误体检查均为 `"error" in body`（例如 `test_first_deal.py:29,72,136,150,162`、`test_regression.py:120,139,145,155,169`），没有 `body["error"] == ...`。TASK 明确写出的 `CERTIFICATE_MISSING`、`CERTIFICATE_EXPIRED`、`NOT_APPROVED`、`FROZEN` 等 CODE 即使返回错误字符串也不会被拦住。HTTP 409/422 这一层（AC3 的“错误码统一 409 与 422”字面）是覆盖的。  
   参考实现静态上返回正确 CODE（`services.py` 中 `valid_certificates` 的 `CERTIFICATE_MISSING`/`CERTIFICATE_EXPIRED` 以及 `NOT_APPROVED`/`FROZEN`），但没有被逐字断言。

4. **缺失证照与“未先扫描”的直接证照校验未断言（TASK.md:85、:104）**  
   所有首营审批测试的目标都先创建了证照；没有“无有效证照 → 409 CERTIFICATE_MISSING”的审批失败路径。所有冻结拦截测试都先调用 `/api/expiry/scan/`（如 `test_freeze.py:31-32,62-63,84-85`），因此“证照已过期但尚未扫描、冻结标记尚未置位时，采购/入库仍必须因直接证照校验而 409”的分支没有覆盖。候选若只在采购单检查 `frozen` 标志而不直接校验证照有效期，可能通过现有 32 例而违反 TASK 2.2 的第 4 条。参考实现静态上有 `_check_available` 直接调用 `valid_certificates`（solution-ref `gsp/services.py`），但 verifier 没有验证。

5. **产品（product）目标的变更与还原未断言（TASK.md:140-145、:150-152）**  
   `test_change_versions.py` 的变更发起/批准/驳回/按编号还原都只针对 `supplier`（`:18-239`；`_archives` 也只查 supplier）。TASK 明确允许对 `product` 变更 `name, approval_no, specification, supplier_id`，并明确 `archives/restore` 支持两种 target_type；产品路径（尤其 `supplier_id` 改挂、产品档案版本链、产品还原）完全没有断言。这是 32 例里最明显的功能维度缺口。

6. **权限/状态负向路径覆盖不全（TASK.md:33、:79、:84、:87-88、:141-145、:152）**  
   已覆盖首营/变更的 4 个 403 断言和若干 409/422；但以下显式契约没有断言：
   - 缺失/未知 `X-User-Id` 的 401（`TASK.md:33`）；全 verifier 无 401、无 404 断言（按 `== 404` 计数为 0）。
   - admin 不得发起首营（`:79`）；非发起人 resubmit 403、非 rejected resubmit 409（`:88`）；非 quality reject 403（`:87`）；quality 自己发起变更后再自审的 403；变更重复 pending 的 409（`:141`）；非 quality 还原 403、目标/版本不存在 404（`:152`）。
   - 非法 `target_type` 422、`quantity`/`unit_price` 非正整数 422、品种不属于供应商 422（`:101`、`:106`、`:140`）；供应商/品种不存在 404。
   - 首营驳回后目标 `first_deal_status` 应为 `"rejected"` 只被较弱地断言为 `!= "approved"`（`test_first_deal.py:138`、`:180`）；resubmit 后清空 `decision_reason/decided_by/decided_at` 未断言。

7. **换证版本元数据与审计动作名单未断言（TASK.md:116、:175-176）**  
   换证测试只断言新旧证书 ID 不同、旧证状态为 `archived`、归档列表可查（`test_change_versions.py:166-207`、`test_expiry_alerts.py:82-95`）；没有断言新证 `version = 该类历史最大 version + 1`、旧证 `replaced_by` 指向新证。审计只断言了 `change_request.approve` 与 `supplier.create` 两个 action（`test_purchase_audit.py:127-138`）；TASK 第 4.4 节固定名单中的 `first_deal.*`、`purchase_order.create`、`inbound.create`、`supplier.freeze`、`product.freeze`、`product.unfreeze` 等没有断言。候选漏写这些审计动作，现有 32 例仍可能通过。

### 3.3 可选增强（低优先级，更偏边界/健壮性）

- 到期日当天 `days_remaining == 0` 时仅生成 `"7"` 级预警的断言；现有测试只验证“当天不冻结”（`test_freeze.py:26-29`），没有查当天预警级别。
- 31 天、8 天等紧邻阈值边界；现有测试只有 90/91、30、7、0、-1，没有 31/8。TASK 只要求 90/30/7/过期边界，故不阻断。
- 同一 owner 多张有效证照的“全部未过期”校验；现有每个 owner 只创建一张相关证照。
- 供应商续期通过时，仅“自身有效证照全部未过期的已批准品种”解冻的边界；现有测试只验证一个品种被解冻，没有验证过期品种仍保持冻结。
- 一次冻结多个品种的级联数量；现有每个供应商最多一个测试品种。
- 首营/变更申请响应的字段完整度：`decided_at`、`decision_reason`、`reason`、`applied_version` 等未逐字段断言；`snapshot.taken_on`、证照快照的 `id`/`issuer`/`version` 等字段也未完整断言。
- 列表筛选组合（如 `/api/alerts/?level=&owner_type=&owner_id=&certificate_id=`、`/api/audits/?action=`、`/api/first-deals/?status=`）和空结果行为未系统覆盖。
- “曾审核人”不得再次审核同一申请（`TASK.md:84`）的可选边界；现有只测当前发起人/自审。

---

## 4. 实际复跑记录

### 4.1 环境与命令

- 解释器：`<task>\venv313\Scripts\python.exe`
- 版本：Python 3.13.18；Django 5.1.15；psycopg 3.3.11；pytest 8.4.2；pytest-django 4.11.1
- 数据库：PostgreSQL 17.6，`127.0.0.1:5433`；用户 `postgres`；口令仅通过环境变量提供，本报告不记录口令
- 每个候选使用独立 `GSP_VERIFY_DB_NAME`：`rv18838_sol_20261230a`、`rv18838_alt_20261230a`、`rv18838_main_20261230a`、`rv18838_e1_20261230a`、`rv18838_e2_20261230a`、`rv18838_e3_20261230a`（pytest-django 使用对应 `test_*` 库，`--create-db` 每次重建）
- 命令（在对应 `wt-*` 下复跑，`GSP_DB_HOST/PORT/USER/PASSWORD` 从环境变量给出）：

```text
<venv>\Scripts\python.exe verifier\run_verifier.py --candidate workspace --pytest-args -rf --tb=line
```

实际调用时 `--candidate` 使用了各 `wt-*\workspace` 的绝对路径，`run_verifier.py` 位于对应 worktree 的 `verifier/`。

### 4.2 结果汇总

| 候选 | commit | pytest 汇总行（本次实测） | 退出码 | 结论 |
|---|---|---|---|---:|
| solution-ref | `beb7d2c72796ee57ede7680deaf6df182d2f87b4` | `32 passed in 1.86s` | 0 | 全部通过 |
| alt-ref | `c3346419156e216f2b62aff11230a2d43d17f8e8` | `32 passed in 1.61s` | 0 | 全部通过 |
| main（初始 v1） | `4317e61d54ff5f17c04473f2e59b82f55608751a` | `28 failed, 4 passed in 0.72s` | 1 | 基线符合预期 |
| evade-1 | `5c9ada791d408e9cb7c133478eadbfbac2774431` | `2 failed, 30 passed in 1.48s` | 1 | 被过期证照断言拦住 |
| evade-2 | `be47def8174efa7df099d02d95fc1081e40d3a84` | `2 failed, 30 passed in 1.47s` | 1 | 被快照持久化断言拦住 |
| evade-3 | `689b2ebb862c812f9c86d3556bad14952c03334c` | `4 failed, 28 passed in 1.96s` | 1 | 被旧值/审计断言拦住 |

实际使用的候选路径均位于各自 `wt-*\workspace`；六个 worktree 的 HEAD 与背景给定 SHA 一致，复核前后 `git status --short` 均为空。

### 4.3 失败用例名与失败性质

**main（28 failed）**  
通过的 4 个恰是“初始回归 4”：`test_regression_supplier_create`、`test_regression_certificate_upload_and_expiry_parse`、`test_regression_supplier_list_filter`、`test_regression_expiry_date_calculation`。其余 28 个全部失败：

- `test_change_versions.py`（6）：`test_key_field_change_creates_pending_request`、`test_pending_change_keeps_old_value`、`test_approved_change_uses_new_version_for_new_orders`、`test_rejected_change_leaves_target_unchanged`、`test_archived_certificate_is_queryable`、`test_restore_archive_version_by_number`。
- `test_expiry_alerts.py`（5）：`test_alert_90_days_before_expiry`、`test_alert_30_days_escalation`、`test_alert_7_days_urgent`、`test_duplicate_scan_does_not_duplicate_alert`、`test_renewal_recalculates_alerts_by_new_expiry`。
- `test_first_deal.py`（6）：`test_unapproved_supplier_blocks_purchase_order`、`test_unapproved_product_blocks_inbound`、`test_purchaser_can_initiate_first_deal`、`test_quality_can_approve_valid_certificate`、`test_purchaser_cannot_self_approve`、`test_rejected_application_can_be_modified_and_resubmitted`。
- `test_freeze.py`（5）：`test_expired_certificate_freezes_supplier_and_products`、`test_frozen_supplier_blocks_purchase_order`、`test_frozen_product_blocks_inbound`、`test_unfreeze_requires_renewal_approval`、`test_unfreeze_restores_purchase_and_inbound`。
- `test_purchase_audit.py`（4）：`test_purchase_order_stores_archive_version_snapshot`、`test_later_change_does_not_alter_historical_order_display`、`test_audit_records_before_after_and_actor`、`test_audit_is_immutable`。
- `test_regression.py`（2）：`test_permission_cross_role_approval_forbidden`、`test_error_codes_409_and_422`。

基线失败主要是新端点尚不存在（404）与初始工程没有首营/变更/快照/审计能力导致的 setup/业务断言失败；4 个初始回归通过，符合 TASK 第 5 节“初始 28 failed/4 passed”。

**evade-1（2 failed）**

- `test_first_deal.py::test_quality_can_approve_valid_certificate`：在 `verifier/test_first_deal.py:135` 失败，审批已过期证照的首营申请返回 `200`，而断言要求 `409`。
- `test_freeze.py::test_unfreeze_requires_renewal_approval`：在 `verifier/test_freeze.py:146` 失败，续期新证本身已过期时审批仍返回 `200`，断言要求 `409`。

对照 `git diff solution-ref..evade-1 -- workspace/gsp/services.py`：该规避删除了 `approve_first_deal` 中对目标/供应商调用 `valid_certificates(...)` 的校验。两个失败都落在“过期证照不得批准”的业务断言，属于预期业务失败，不是环境、导入或 setup 错误。

**evade-2（2 failed）**

- `test_purchase_audit.py::test_purchase_order_stores_archive_version_snapshot`：在 `verifier/test_purchase_audit.py:61` 失败；换证后历史采购单快照只剩换发后的新证，缺少下单时旧证 `SYN-CERT-PA-S-甲`。
- `test_purchase_audit.py::test_later_change_does_not_alter_historical_order_display`：在 `verifier/test_purchase_audit.py:91` 失败；供应商改名后，历史采购单的 `snapshot.supplier.name` 变成了新名称，旧名称丢失。

对照 `git diff solution-ref..evade-2`：`create_purchase_order` 把 `snapshot` 写为 `{}`，并在视图中用 `build_snapshot(o.supplier, o.product, clock.today())` 实时拼展示。两个失败都落在快照持久化/历史不变性的业务断言，属预期业务失败。

**evade-3（4 failed）**

- `test_change_versions.py::test_key_field_change_creates_pending_request`：`verifier/test_change_versions.py:38` 失败，刚发起、尚待审批的变更已把供应商名称改成新值。
- `test_change_versions.py::test_pending_change_keeps_old_value`：`verifier/test_change_versions.py:75` 失败，审批中仍读到新名称而非旧值。
- `test_change_versions.py::test_rejected_change_leaves_target_unchanged`：`verifier/test_change_versions.py:160` 失败，变更被驳回后目标名称仍是新名称。
- `test_purchase_audit.py::test_audit_records_before_after_and_actor`：`verifier/test_purchase_audit.py:131` 失败，`change_request.approve` 审计的 `before.name` 记录成新名称，而不是旧名称。

对照 `git diff solution-ref..evade-3`：`create_change_request` 在创建申请时就把规范化后的字段 `setattr` 到目标并保存。四个失败都落在“审批中/驳回后旧值保持”和“审计 before 应为旧值”的业务断言，属预期业务失败。

### 4.4 区分度结论

三类规避的失败均落在各自设计要验证的业务断言上：

- evade-1：审批不校验证照有效期 → 过期审批用例失败；
- evade-2：采购单不落快照、展示时实时关联 → 历史快照/历史单据用例失败；
- evade-3：发起变更即覆盖旧值 → 审批中旧值、驳回不变、审计 before 用例失败。

第二正确实现 `alt-ref` 与参考解 `solution-ref` 均通过 32/32。`git diff --stat solution-ref..alt-ref` 显示 alt-ref 对 `workspace/gsp/services.py` 有 186 行差异（131 insertions/55 deletions），不是简单改注释；其独立复跑通过 32 例，支持“第二正确实现同过 32 例”的核对。

---

## 5. 与 EVIDENCE.md / SELF-CHECK.md 的核对（计数先独立完成）

- **计数一致**：`EVIDENCE.md:50-54` 的“10 文件、32 例”、逐文件 6/6/5/5/6/4 与本次独立清点一致。
- **分支结果一致**：`EVIDENCE.md:9-14` 的 32P、32P、2F/30P、2F/30P、4F/28P、4F/28P 与本次实测一致；失败用例名也一致（`EVIDENCE.md:27-29`）。其 `main` 行写的是 `42b3c85...`，而本次交付仓库实际 `main` HEAD 是 `4317e61...`；这是文档中的分支 SHA 未同步（workspace/verifier 内容未变），不影响 verifier 的 32 例结论，但建议在最终交付说明中更新或标明基线 SHA 口径。
- **环境说明**：`EVIDENCE.md:3`、`SELF-CHECK.md:80` 记录原执行环境为 Python 3.10.11 / pytest 9.2.0；本次复核按任务提供的 `venv313`（Python 3.13.18 / pytest 8.4.2 / Django 5.1.15 / psycopg 3.3.11 / pytest-django 4.11.1）在 PostgreSQL 17.6 上复跑，结果仍为 32/32（两正确实现）及预期失败数，说明投标所写 Python 3.13/pytest 8 环境也能跑通。
- **SELF-CHECK 的边界表述**：`SELF-CHECK.md:51` 写“90/91/30/31/7/8 天”边界覆盖，但 verifier 实际出现的时钟日期只有：90 天（`test_expiry_alerts.py:33`）、91 天（`:45`）、30 天（`:48`）、7 天（`:57,66,77,97`）、到期日 0 天与次日 -1 天（`test_freeze.py:26,31`）等；未发现 31 天或 8 天的用例。该表述对 verifier 的实际覆盖有轻微夸大，但 TASK 只要求 90/30/7/过期边界，故不影响 AC3 结论。
- **触发器说明**：`EVIDENCE.md:65` 列出的 `gsp_auditlog_no_truncate` 在 solution-ref/alt-ref 的迁移 `0003_audit_immutable.py` 中真实存在，本复核静态核对了 `BEFORE TRUNCATE` 语句；但 verifier 的断言只覆盖 UPDATE/DELETE，正如第 3.2 节所述。
- `EVIDENCE.md`/`SELF-CHECK.md` 的统计与区分度主张，除上述 SHA/边界表述差异外，与本次独立复跑结果一致。

---

## 6. 复核结论

**复核结论：通过。**

理由：

1. **独立 oracle 成立**：期望值来自 TASK 公开 HTTP 契约与手写字面值；除明确保留的 `User`/`Supplier` 模型和指定 `gsp_auditlog` 表外，不依赖候选新增模型名。verifier 期望值不是从候选实现内部推导的。
2. **交付规格吻合**：10 个受控文件、32 个用例，AC3 七组划分为 4 + 6 + 5 + 5 + 6 + 4 + 2；按文件计数 6 + 6 + 5 + 5 + 6 + 4 = 32，与投标 AC3 和 TASK 第 5 节吻合。
3. **覆盖了 AC3 点名的功能/回归/权限/错误码/审计/时钟/快照/还原核心路径**：32 例中均有实质断言；重点的未批禁止采购与入库、过期冻结、续期审核解冻、审批中旧值、通过后新版本、快照持久化、审计前后值、数据库层 UPDATE/DELETE 拒绝、90/30/7/过期边界均有直接断言。
4. **区分度与稳定性本次实测成立**：solution-ref 与 alt-ref 各 `32 passed`；main `28 failed, 4 passed`；evade-1 `2 failed, 30 passed`、evade-2 `2 failed, 30 passed`、evade-3 `4 failed, 28 passed`；三组规避的失败都落在预期业务断言上，无环境/导入假失败。
5. **未发现阻断性缺陷**：没有错期/空断言、没有候选自生成的期望值、没有导入候选新增模型、没有发现正确实现被误杀或规避实现漏网。

**口径边界（必须与“通过”一起理解）**：本报告的“通过”是对投标 AC3 的 verifier 交付（10 文件/32 例、七组主题、独立 oracle、区分度、第二正确实现同过）作出的。它不等于宣称 32 例已覆盖 `TASK.md` 全文的每一条款。第 3.2 节列出的 TRUNCATE、扫描计数/幂等审计、精确错误 CODE、缺失证照/未扫描直接校验、产品变更与还原、若干 401/403/404/409/422 负向路径、换证版本元数据与审计动作名单等，是**真实的合同级覆盖缺口**，现有 32 例不会断言它们。如果验收口径是“verifier 只对投标 AC3 的 32 例负责”，结论为通过；如果验收口径是“verifier 必须对 TASK 全文逐条形成断言、作为完备验收闸门”，则当前应记为**有条件通过**，建议至少补齐第 3.2 节第 1–6 项后再按该更严格口径认证，且不应将当前 32/32 当作 TASK 每一条款的独立证明。

---

## 7. 身份声明（再次明确）

本复核者为 **AI 独立技术复核者**，使用脱敏标识 **Independent-AI-Reviewer-18838-01**。本报告不是人类工程师签署报告，不替代真人工程师签字、雇主或平台的独立审查；本报告没有也无意伪造任何真人姓名、签名、雇主、资质或人工复核记录。任何将本报告用作验收材料的流程，请同时保留本身份声明与“AI 复核”性质。

---

## 8. 可直接引用的精简段落（不超过 400 字）

独立技术复核声明：本复核者为 AI（代号 Independent-AI-Reviewer-18838-01），非人类工程师；报告不替代真人工程师签字或平台独立审查。复核对象为 ClawHunt #18838 的 p18838-gspkit verifier（10 文件 32 例），已在六个 worktree 独立复跑：solution-ref、alt-ref 各 32 passed；main 28 failed/4 passed；evade-1/2 各 2 failed/30 passed、evade-3 4 failed/28 passed，失败均为预期业务失败。期望值来自公开 HTTP 契约与手写字面值，不依赖候选新增模型；独立计数为 4/6/5/5/6/4/2。结论：通过（限于投标 AC3 的 32 例与区分度承诺）；TASK 全文仍有未被 32 例断言的残余覆盖点，见 §3.2。
