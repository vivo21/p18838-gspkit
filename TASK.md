# gspkit 任务说明：药店 GSP 首营资料与证照效期管理（三轮回需求变更）

> 本文件是给候选实现者的任务书。初始工程见 `workspace/`（v1）；参考解在分支 `solution-ref`，另有第二正确实现 `alt-ref` 与三个规避实现 `evade-1..3`。独立验收器在 `verifier/`（10 个文件、32 个用例）。

## 0. 背景与初始状态

`workspace/` 是一个可独立启动的 Django 5.1 + PostgreSQL JSON API 工程 `gspkit`（药店 GSP 质量管理系统 v1）。初始版本只具备：

- 人员（`gsp_user`：采购员 purchaser、质量负责人 quality、管理员 admin）；
- 供应商建档 / 列表筛选（`gsp_supplier`）；
- 品种建档 / 列表（`gsp_product`）；
- 证照上传、按 `valid_months` 解析到期日、证照列表与单条查询（`gsp_certificate`）。

**初始版本明确不具备**：首营审批、证照过期冻结与下游拦截、效期分级预警、变更审批与档案版本、采购单快照、审计记录。

### 0.1 运行环境与命令

- Python 3.10+；依赖见 `workspace/requirements.txt`（Django 5.1、psycopg 3、pytest、pytest-django）。
- 数据库必须是 PostgreSQL 17（本包实测 PostgreSQL 17.6，默认连接 127.0.0.1:5433）。
- 连接参数全部来自环境变量：`GSP_DB_NAME`、`GSP_DB_USER`、`GSP_DB_PASSWORD`（或 `PGPASSWORD`）、`GSP_DB_HOST`、`GSP_DB_PORT`。仓库不包含任何真实凭证。
- 可注入时钟：环境变量 `GSP_NOW`（ISO8601，带时区；未设置时取系统 UTC 时间）。所有“今天/到期/预警/冻结”判断必须通过 `gsp.clock.now()` / `gsp.clock.today()`，使验收器能够拨动时钟到 90/30/7 天与过期边界。

常用命令（在 `workspace/` 下）：

1. 迁移：`python manage.py migrate`
2. 自检：`python manage.py check`
3. 演示数据：`python manage.py seed_gsp`（固定 `SEED=20261227`，确定性幂等；初始版生成 60 供应商 / 300 品种 / 800 证照 / 4 人员；完成需求变更后另生成 500 条首营/变更审批与 300 张采购单）
4. 启动：`python manage.py runserver 0.0.0.0:8225`
5. 自带测试：`python -m pytest -q gsp/tests/test_baseline.py`

### 0.2 通用接口约定

- 所有 `/api/` 接口（`/api/health` 除外）要求请求头 `X-User-Id: <gsp_user.id>`；缺失或未知用户 → **401**，JSON 体至少含 `error` 键。
- 请求/响应均为 JSON；日期字段 `YYYY-MM-DD`；时间字段 ISO8601。
- 错误体统一为 `{"error": "<CODE>", "detail": "<说明>"}`：
  - **403**：越权（角色不符、申请人自审、非质量负责人还原档案等）；
  - **404**：对象不存在；
  - **409**：状态/业务冲突（未通过首营、已冻结、证照过期/缺失、重复待审、非法状态流转等）；
  - **422**：参数校验失败（缺字段、类型错误、未知变更字段、非法日期等）。
- 角色固定为 `purchaser`（采购员）、`quality`（质量负责人）、`admin`。首营与变更的**发起**可由 purchaser 或 quality 执行；**审核/驳回**只能由 quality 执行，且审核人不得是该申请的发起人（岗位分离）。
- 响应中的数字 ID 为数据库主键。

### 0.3 必须保留的既有模型与字段

不得改名或删除：`gsp_user`（`name`、`role`）、`gsp_supplier`（`name`、`license_no`、`legal_rep`、`address`、`contact`、`status`）、`gsp_product`（`supplier`、`name`、`approval_no`、`specification`、`status`）、`gsp_certificate`（`owner_type`、`owner_id`、`cert_type`、`certificate_no`、`issued_at`、`expires_at`、`valid_months`）。可以新增字段、新增模型与新增表。

审计记录必须落在表 **`gsp_auditlog`**，至少含列：`id`、`actor_id`、`action`、`object_type`、`object_id`、`before`、`after`；`before`/`after` 为 JSON。该表必须由**数据库层**拒绝 `UPDATE`/`DELETE`/`TRUNCATE`（例如 PostgreSQL 触发器抛错），而不仅是在 API 层不提供修改入口。

---

## 1. 现有接口（v1，必须保持行为）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 返回 `{"ok": true, "now": "..."}`，无需登录头 |
| POST | `/api/suppliers/` | 建档供应商（必填 `name`、`license_no`；可选 `legal_rep`、`address`、`contact`）→ 201 |
| GET | `/api/suppliers/?status=&q=` | 列表；`status` 精确过滤，`q` 按名称模糊过滤 |
| GET | `/api/suppliers/{id}/` | 供应商详情 |
| POST | `/api/products/` | 建档品种（必填 `supplier_id`、`name`、`approval_no`；可选 `specification`）→ 201 |
| GET | `/api/products/?supplier_id=` | 品种列表 |
| GET | `/api/products/{id}/` | 品种详情 |
| POST | `/api/certificates/` | 上传证照 → 201；见下方到期日规则 |
| GET | `/api/certificates/?owner_type=&owner_id=&include_archived=1` | 证照列表 |
| GET | `/api/certificates/{id}/` | 单条证照（归档旧证也能查到） |

证照到期日规则：请求提供 `expires_at` 时直接采用；未提供时必须提供 `issued_at` 与正整数 `valid_months`，到期日 = 起始日按自然月推进 `valid_months` 个月再减 1 天（含起始日），例如 `2026-01-01` + 12 个月 → `2026-12-31`，`2025-02-28` + 12 个月 → `2026-02-27`。`expires_at` 不得早于 `issued_at`（422）。证照 JSON 至少含 `id, owner_type, owner_id, cert_type, certificate_no, issued_at, expires_at, valid_months, status, version, days_remaining, expired`；`days_remaining = expires_at - 今天`，`expired = days_remaining < 0`。

供应商/品种 JSON 至少含 `id, name, license_no/approval_no, supplier_id(品种), status, first_deal_status, frozen, frozen_reason, version`。

---

## 2. 第一轮变更：首营审批与过期冻结

### 2.1 首营审批

新增接口：

- `POST /api/first-deals/`，body `{"target_type": "supplier"|"product", "target_id": <int>, "note": "<可选>"}` → 201，返回申请（字段至少 `id, target_type, target_id, status, initiated_by, note, decision_reason, decided_by, created_at, decided_at`）。
  - 发起人可为 purchaser 或 quality（admin 不得发起，403）；目标不存在 → 404；`target_type` 非法 → 422。
  - 若目标 `first_deal_status == "approved"` 且未冻结：409（无需重复发起）；若已有 `pending` 申请：409。
  - 对**未批准过**的目标发起后，目标 `first_deal_status` 置为 `"pending"`；对已批准但被冻结的目标发起（续期复核）时保留其 `first_deal_status`。
- `GET /api/first-deals/?target_type=&target_id=&status=` → `{"items": [...]}`。
- `POST /api/first-deals/{id}/approve/` → 200：
  - 仅 quality；非 quality → 403；审核人 == 发起人（或曾审核人）→ 403；状态非 pending → 409。
  - **有效期校验**：目标当前有效证照（`status="valid"`）至少 1 张，且**所有**有效证照均未过期（`expires_at >= 今天`）；缺失 → 409 `CERTIFICATE_MISSING`，过期 → 409 `CERTIFICATE_EXPIRED`。产品首营还要求其供应商已通过首营、未冻结且供应商有效证照全部未过期，否则 409。
  - 通过后：申请 `status="approved"`、`decided_by`、`decided_at` 落库；目标 `first_deal_status="approved"`、`frozen=false`、`frozen_reason=""`；供应商续期通过时，其下 `first_deal_status="approved"` 且自身有效证照全部未过期的品种一并解冻。
- `POST /api/first-deals/{id}/reject/`，body `{"reason": "..."}` → 200：仅 quality、非发起人；pending → rejected；未批准目标的 `first_deal_status` 置为 `"rejected"`；不改动其它档案。
- `POST /api/first-deals/{id}/resubmit/`，body `{"note": "..."}`（`note` 可选）→ 200：只有**发起人**可以修改再提（否则 403）；只有 rejected 可以再提（否则 409）；状态回到 pending，清空 `decision_reason/decided_by/decided_at`，`note` 更新；未批准目标的 `first_deal_status` 回到 `"pending"`。

### 2.2 下游拦截（未批禁止 / 冻结拦截）

新增接口：

- `POST /api/purchase-orders/`，body `{"supplier_id", "product_id", "quantity", "unit_price"}` → 201（采购单）。
- `GET /api/purchase-orders/`、`GET /api/purchase-orders/{id}/`。
- `POST /api/inbounds/`，body `{"supplier_id", "product_id", "quantity"}` → 201（入库单）。
- `GET /api/inbounds/`。

采购单与入库单创建时统一校验（失败为 409，错误体含 `error`）：

1. 品种必须属于该供应商（否则 422）；
2. 供应商与品种都 `first_deal_status == "approved"`（否则 409 `NOT_APPROVED`）；
3. 供应商与品种都 `frozen == false`（否则 409 `FROZEN`）；
4. 供应商与品种的有效证照均存在且全部未过期（否则 409 `CERTIFICATE_MISSING`/`CERTIFICATE_EXPIRED`）。

`quantity`、`unit_price` 必须为正整数（422）。供应商/品种不存在 → 404。

### 2.3 过期冻结与续期解冻

- 新增 `POST /api/expiry/scan/` → 200，返回 `{"alerts_created": n, "suppliers_frozen": n, "products_frozen": n}`；同时提供管理命令 `python manage.py expiry_scan`。
- 扫描规则：只看 `status="valid"` 的证照；若 `expires_at < 今天`（`days_remaining < 0`）视为过期：
  - 生成 `level="expired"` 的预警（与证照、到期日唯一）；
  - 供应商证照过期 → 该供应商 `frozen=true`、`frozen_reason="certificate_expired"`，并**级联冻结其全部品种**；
  - 品种证照过期 → 该品种 `frozen=true`、`frozen_reason="certificate_expired"`；
  - 冻结/解冻状态变更与预警创建必须**幂等**：同一状态重复扫描不重复计数、不重复写审计。
- 续期：向 `/api/certificates/` 提交同一 `owner_type`、`owner_id`、`cert_type` 的新证照时，旧的有效证照自动归档（`status="archived"`、`replaced_by` 指向新证），新证 `version = 该类型历史最大 version + 1`。**上传新证本身不解冻**；必须再发起首营/续期复核并由质量负责人批准（且批准时有效证照全部未过期）才解冻。批准后，该供应商及其证照仍有效的品种恢复为未冻结，采购单/入库单恢复可创建。

---

## 3. 第二轮变更：效期分级预警与续期重算

- 预警表由 `expiry_scan` 生成；`GET /api/alerts/?level=&owner_type=&owner_id=&certificate_id=` → `{"items": [...]}`，每项至少含 `id, certificate_id, level, expires_at, owner_type, owner_id, cert_type, certificate_no, created_at`。
- 分级（按 `days_remaining = expires_at - 今天`，仅对 `status="valid"` 证照）：
  - `0 <= days <= 7` → `level="7"`（紧急）
  - `0 <= days <= 30`（且不在 7 天内）→ `level="30"`（升级）
  - `0 <= days <= 90`（且不在 30 天内）→ `level="90"`（提前预警）
  - `days > 90` → 不生成预警
  - `days < 0` → 仅 `level="expired"`（并触发 2.3 冻结）
- 同一 `(certificate_id, level, expires_at)` 只生成一条预警：同一时钟重复扫描不得重复。
- 续期换证后：旧证归档、不再参与预警；新证按其**新到期日**重新计算并生成对应级别的预警（例如新证距到期 >90 天时无预警，拨到新到期日前 7 天扫描才生成 `"7"`）。旧证历史预警保留可查。
- 时钟由 `GSP_NOW` 驱动，验收器会拨到到期前 90/30/7 天与到期次日边界。

---

## 4. 第三轮变更：变更版本与采购快照、审计

### 4.1 关键项变更审批

- `POST /api/change-requests/`，body `{"target_type", "target_id", "changes": {...}, "reason": "<可选>"}` → 201（申请，字段至少 `id, target_type, target_id, status, changes, reason, requested_by, decision_reason, decided_by, created_at, decided_at, applied_version`）。
  - `changes` 非空对象；允许字段：供应商 `name, license_no, legal_rep, address, contact`；品种 `name, approval_no, specification, supplier_id`。含未知字段或非法值 → 422。品种的 `supplier_id` 必须指向存在的供应商（422）。
  - 同一目标已有 `pending` 变更 → 409。
  - **创建申请不得改动目标当前值**：审批中旧值继续有效（列表/详情/新建采购单均读到旧值与旧版本）。
- `GET /api/change-requests/?target_type=&target_id=&status=` → `{"items": [...]}`。
- `POST /api/change-requests/{id}/approve/` → 200：仅 quality、非申请人、状态 pending；批准后应用变更，目标 `version` 加 1；原 active 档案版本置为 `archived`，写入新的 active 档案版本（`version` 为新版本号，`data` 为新值）；之后的新采购单使用新版本号与快照；申请落 `applied_version`。
- `POST /api/change-requests/{id}/reject/`，body `{"reason": "..."}` → 200：仅 quality、非申请人、pending；驳回后目标值与版本不变，不产生新档案版本。

### 4.2 档案版本链

- 供应商/品种创建时生成 `version=1` 的 active 档案版本。
- `GET /api/archives/?target_type=&target_id=` → `{"items": [...]}`，每项至少含 `id, target_type, target_id, version, data, status, created_by, created_at`；`data` 为 `name, license_no, legal_rep, address, contact`（供应商）或 `name, approval_no, specification, supplier_id`（品种）。按 `target_type, target_id, version` 升序。
- 旧证归档可查：`GET /api/certificates/?include_archived=1` 同时返回 valid 与 archived；`GET /api/certificates/{id}/` 对归档旧证返回 200 且 `status="archived"`。默认列表只返回 valid。
- `POST /api/archives/restore/`，body `{"target_type", "target_id", "version"}` → 200：仅 quality（否则 403）；按版本号取档案数据还原到目标当前值。还原以**追加新版本**的方式实现：`version = 当前 version + 1`，原 active 置 archived，新 active 的 `data` 等于被还原版本的数据，旧版本记录全部保留。返回至少 `{"target_type", "target_id", "restored_from": <旧版本号>, "version": <新版本号>, "data": {...}}`。目标或版本不存在 → 404。

### 4.3 采购快照

`POST /api/purchase-orders/` 成功时**持久化**下单时的档案快照（写进采购单表/记录，而不是展示时实时查询当前档案）。采购单 JSON 至少含：

```
id, supplier_id, product_id, quantity, unit_price, supplier_version, product_version, status, snapshot, created_by, created_at
snapshot = {
  "supplier": {name, license_no, legal_rep, address, contact, id, version},
  "product": {name, approval_no, specification, supplier_id, id, version},
  "supplier_certificates": [{id, cert_type, certificate_no, issued_at, expires_at, version}, ...],
  "product_certificates": [...],
  "taken_on": "YYYY-MM-DD"
}
```

- `GET /api/purchase-orders/{id}/` 必须返回**下单时落库的** `snapshot`：之后供应商改名、换版本、换发并归档旧证，历史采购单展示仍为下单时名称/版本/证照清单；新采购单则使用新名称与新版本号。
- `supplier_version`/`product_version` 为下单时目标的 `version`。

### 4.4 审计

- 审计表 `gsp_auditlog`（见 0.3）；`GET /api/audits/?object_type=&object_id=&action=` → `{"items": [...]}`，每项至少含 `id, actor_id, action, object_type, object_id, before, after, created_at`。
- 关键事件的 `action` 命名固定：`supplier.create`、`product.create`、`certificate.create`、`first_deal.create`、`first_deal.approve`、`first_deal.reject`、`first_deal.resubmit`、`change_request.create`、`change_request.approve`、`change_request.reject`、`archive.restore`、`purchase_order.create`、`inbound.create`、`supplier.freeze`、`product.freeze`、`product.unfreeze`。
- `change_request.approve` 审计的 `before`/`after` 必须分别记录应用前/应用后的档案关键字段（如 `name`、`license_no`），`actor_id` 为审核人；`supplier.create` 的 `actor_id` 为创建人。
- 数据库层强制只增不改：对 `gsp_auditlog` 执行 `UPDATE`/`DELETE`/`TRUNCATE` 必须抛出数据库错误，行数据保持不变。API 不提供修改/删除审计的入口。

---

## 5. 验收方式（32 例）

在仓库根目录运行（连接参数用环境变量给出，勿把口令写入文件）：

- 参考解分支：`git checkout solution-ref`，然后 `python verifier/run_verifier.py --candidate workspace`
- 其他实现：`solution/alternative.patch` 用于生成第二正确实现；`evasion/evade-*.patch` 是应当被拦住的规避实现。

verifier 的 32 个用例（10 个文件）：

- `verifier/test_regression.py`（6）：初始回归 4 例（供应商建档、证照上传与到期日解析、列表筛选、到期日自然月计算）+ 权限与错误码 2 例（越权审批 403、统一 409/422）。
- `verifier/test_first_deal.py`（6）：未批禁止采购下单、未批禁止入库、采购员可发起首营、质量负责人可审核且过期证照不得批准、采购员不可自审、驳回后可修改再提。
- `verifier/test_freeze.py`（5）：证照过期自动冻结供应商及品种、冻结供应商不可建采购单、冻结品种不可入库、解冻须续期审核通过（上传新证不解冻且过期续期证照审批被拒）、解冻后恢复采购与入库。
- `verifier/test_expiry_alerts.py`（5）：提前 90 天预警、30 天升级、7 天紧急、同证照重复扫描不重复、续期后按新到期日重算。
- `verifier/test_change_versions.py`（6）：关键项变更发起审批、审批中旧值继续有效、通过后新单用新版本、驳回不变更、旧证归档可查、快照版本可按编号还原。
- `verifier/test_purchase_audit.py`（4）：采购单保存档案版本快照（含换证后历史快照不变）、后续变更不改历史单据展示、审计含前后值与操作人、审计不可修改删除（数据库层）。

判定：参考解与第二正确实现各 32/32 通过；初始工程与三个规避实现必须失败对应断言（初始 28 failed/4 passed；evade-1 2 failed；evade-2 2 failed；evade-3 4 failed，均以实际运行记录为准）。
