# gspkit 三轮需求变更轨迹（trajectory）

> 场景为药店 GSP 质量管理系统，全部数据合成。初始工程 `workspace/` 为 v1；三轮变更依次落地为首营审批与冻结、效期预警与续期、变更版本与采购快照/审计。每轮都要求保留既有接口与数据（回归不破坏）。

## 第 1 轮：首营审批与过期冻结

**用户反馈（真实场景）**

> 现在系统只能给供应商、品种建档和上传证照。首营没批也能直接下采购单、入库，质量负责人审批完全靠线下；证照过期了系统也看不出来，采购员照常下采购单、仓库照常收货。先把这道闸门加上：采购员可以发起首营，质量负责人审核，采购员不能自审。未批准的首营供应商或品种禁止采购下单和入库；证照一过期供应商自动冻结，其品种一并停售；续期不是上传新证就行，必须走审核通过后解冻。保留现有建档、列表筛选、证照上传与到期日计算。

**本轮要求（验收点）**

1. 供应商首营：采购员发起 → 质量负责人批准；未批准时采购单创建被拒（409）。
2. 品种首营：批准依赖供应商已通过首营且未冻结；未批准时入库单被拒（409）。
3. 岗位分离：采购员不能审核（403）；质量负责人不得审核自己发起的申请（403）。
4. 驳回后可修改 `note` 并再次提交，状态回到待审核，之后可正常批准。
5. 证照过期（`expires_at < 今天`）扫描后：供应商冻结并级联冻结其下品种；冻结供应商不能建采购单、冻结品种不能入库。
6. 续期：上传同类型新证只归档旧证，不解冻；必须发起续期复核并经质量负责人批准（且新证未过期）才解冻；批准后采购/入库恢复。
7. 批准前必须校验证照有效期：证照过期或缺失时批准返回 409，不得“只改状态”放行。
8. 保留 v1 全部接口与行为（初始回归 4 例继续通过）。

**对应验收用例**：`verifier/test_first_deal.py`（6 例）、`verifier/test_freeze.py`（5 例）、`verifier/test_regression.py` 初始回归 4 例与越权 403/错误码 2 例。

## 第 2 轮：效期预警与续期重算

**用户反馈（真实场景）**

> 现在证照到期只会“事后冻结”，质量负责人没法提前处理。要按到期天数分级预警：提前 90 天挂预警，30 天升级，7 天紧急；同一张证照同一到期日不要每次扫描都重复刷预警。续期换证后要按新到期日重新算，不能沿用旧证的预警。时间要可拨（测试要能拨到 90/30/7 天和到期边界），不能写死系统时间。

**本轮要求（验收点）**

1. `expiry_scan`（HTTP `POST /api/expiry/scan/` 与管理命令）按可注入时钟 `GSP_NOW` 计算 `days_remaining`。
2. 分级：`0<=days<=7` → `7`；`8..30` → `30`；`31..90` → `90`；`>90` 不生成；`<0` 生成 `expired` 并冻结。
3. 同一 `(certificate_id, level, expires_at)` 只保留一条预警，重复扫描不重复计数。
4. 到期前 90 天首次扫描生成 `90`；拨到 30 天生成 `30`；拨到 7 天生成 `7`。
5. 续期换证后旧证归档不再参与扫描；新证按新到期日计算：距新到期 >90 天时无预警，拨到新到期日前 7 天才生成 `7`；旧证历史预警保留。
6. 预警列表 `GET /api/alerts/` 支持按 `level`、`owner_type`、`owner_id`、`certificate_id` 过滤，返回字段含 `certificate_no`、`expires_at`、`owner_type`、`owner_id`。

**对应验收用例**：`verifier/test_expiry_alerts.py`（5 例：90 天预警、30 天升级、7 天紧急、不重复、续期重算）。

## 第 3 轮：变更版本、采购快照与只增审计

**用户反馈（真实场景）**

> 现在改供应商名称直接覆盖原值，历史采购单跟着变；审批中的变更也说不清哪一版有效。要补三件事：一是关键登记项变更走审批，审批期间旧值继续有效，批准后才切新版本；驳回不变更；旧证要归档可查；历史档案版本要能按编号还原。二是采购单下单时保存当时的档案版本快照，后续再改名/换版本/换证都不能改历史单据展示，新单才用新版本。三是所有关键动作留审计：谁、对哪条记录、改前什么、改后什么；审计只能追加，数据库层面不允许改删。保留前两轮与 v1 的全部行为。

**本轮要求（验收点）**

1. 供应商关键项（`name, license_no, legal_rep, address, contact`）或品种关键项（`name, approval_no, specification, supplier_id`）变更：发起 `change-requests` 后为 `pending`，目标当前值与 `version` 不变；新建采购单仍用旧值/旧版本。
2. 批准后：目标应用新值，`version+1`；原 active 档案版本归档，新 active 版本写入；新采购单记录新版本与新名称/新快照。
3. 驳回后：目标值与版本不变，无新档案版本。
4. 旧证归档可查：`GET /api/certificates/?include_archived=1` 与单条详情均能读到 `status="archived"` 的旧证；默认列表只给 valid。
5. 按编号还原：质量负责人调用 `POST /api/archives/restore/` 指定旧 `version`，目标当前值回到该版本数据，并以追加方式生成 `version+1` 的新 active 档案，旧版本链完整保留。
6. 采购单快照持久化：`POST /api/purchase-orders/` 返回并落库 `snapshot`（供应商/品种 profile 与版本、有效证照清单与到期日、`taken_on`）；事后供应商改名、换版本、换发并归档旧证，旧采购单 `GET /api/purchase-orders/{id}/` 仍显示下单时快照。
7. 审计：`GET /api/audits/` 返回 `actor_id`、`action`、`object_type`、`object_id`、`before`、`after`；`change_request.approve` 的 `before/after` 含应用前后关键字段，`actor_id` 为审核人；`supplier.create` 的 `actor_id` 为创建人。
8. 审计不可改删：对 `gsp_auditlog` 直接执行 `UPDATE`/`DELETE` 必须抛数据库错误，数据保持不变（触发器已有）。

**对应验收用例**：`verifier/test_change_versions.py`（6 例：发起待审、审批中旧值、通过后新版本、驳回不变、旧证归档可查、按编号还原）、`verifier/test_purchase_audit.py`（4 例：快照落单且换证后不变、后续变更不改历史展示、审计前后值与操作人、审计不可改删）。

## 规避实现与区分度（对应 AC4）

- `evade-1`：审批只改状态，不校验证照有效期 → 过期仍被批准，被 `test_quality_can_approve_valid_certificate` 与 `test_unfreeze_requires_renewal_approval` 拦住（实测 2 failed / 30 passed）。
- `evade-2`：采购单不落快照、展示时实时关联当前档案 → 被 `test_purchase_order_stores_archive_version_snapshot` 与 `test_later_change_does_not_alter_historical_order_display` 拦住（实测 2 failed / 30 passed）。
- `evade-3`：发起变更审批时立即覆盖旧值 → 被 `test_key_field_change_creates_pending_request`、`test_pending_change_keeps_old_value`、`test_rejected_change_leaves_target_unchanged`、`test_audit_records_before_after_and_actor` 拦住（实测 4 failed / 28 passed）。
- `alt-ref`：第二正确实现（状态机转移表 + 对照条件更新），与 `solution-ref` 同跑 32/32 通过；同一场景导出的档案版本链与审计记录（4 条档案版本、13 条审计，忽略时间戳）逐字节一致。
