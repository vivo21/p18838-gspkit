# AC3 独立复核范围与结论（订单消息 #6219）

> 买方 #6219 要求：“补 AC3 独立工程师复核范围和结论，人员可脱敏。”
> 本文如实区分两类复核：**（A）已完成的独立 AI 技术复核**（可展示范围、方法与结论，明确不是人类工程师）；**（B）尚未取得的真人/外部工程师独立复核**（不伪造签字、姓名或资质，交接见 §4）。AC3 原文（平台）：“verifier 由工程师独立设计复核，覆盖功能与回归，含正确性检查，适用时含性能/交互。”

## 1. 复核对象与版本

- 仓库：`vivo21/p18838-gspkit`（公开）
- 代码版本：main `4317e61d54ff5f17c04473f2e59b82f55608751a`（`workspace/` 初始 v1；`verifier/` 树 `7d8731c22a563eff8c12594bdaa3c99c17ab060f`）；`solution-ref beb7d2c72796`、`alt-ref c3346419156e`、`evade-1 5c9ada791d40`、`evade-2 be47def8174e`、`evade-3 689b2ebb862c`。
- 本轮 #6219 只向 main 追加文档/`wheelhouse/`/证据提交；本节复核结论绑定上述六个原有提交，不改写 verifier 或任何实现。
- 复核环境：CPython 3.13.18、Django 5.1.15、psycopg 3.3.11、pytest 8.4.2、pytest-django 4.11.1（仓库 `wheelhouse/` 离线安装）、PostgreSQL 17.6（127.0.0.1:5433）、Windows 10 x64。

## 2. （A）独立 AI 技术复核：范围、方法与结论

- 复核者：**Independent-AI-Reviewer-18838-01**（独立子代理会话；**AI，不是人类工程师**）。复核时间：2026-12-30（Asia/Shanghai）。
- 完整原始报告：`evidence/ai-independent-review-18838.md`（已按 `<repo>`/`<task>` 脱敏本机绝对路径）。复核者未修改仓库源代码、测试或文档。
- 独立性措施：复核者先独立阅读 `TASK.md` 与 `verifier/` 全部 10 个文件并自行计数，之后才看 `EVIDENCE.md`/`SELF-CHECK.md` 做核对；独立在其自己的 `GSP_VERIFY_DB_NAME` 测试库上复跑六个 worktree。

### 2.1 复核范围

1. **文件与用例清点**：`verifier/` 10 个受控文件（`pytest.ini`、`conftest.py`、`helpers.py`、`run_verifier.py`、6 个 `test_*.py`）与 32 个 `def test_`；按投标 AC3 七组独立归类：初始回归 4、首营审批 6、冻结与拦截 5、效期预警 5、变更与版本 6、采购快照与审计 4、权限与回归 2 = 32。
2. **独立 oracle 检查**：期望值是否来自 TASK.md 公开 HTTP 契约、手写字面日期/版本/审计值与测试自己创建的输入，而不是从候选实现内部状态反推；是否只依赖 TASK 明确保留的模型/表（`User`/`Supplier`、`gsp_auditlog`）与公开 HTTP 接口；是否导入候选新增模型名（`FirstDeal|ChangeRequest|ArchiveVersion|PurchaseOrder|InboundOrder|ExpiryAlert|AuditLog`）。结果：**独立 oracle 成立**，未导入候选新增模型；仅有创建测试用户/直接改保留 `Supplier.status` 的允许范围白盒辅助。
3. **AC3 覆盖性**：七组功能与回归、正确性（状态码、目标字段、版本链、快照、审计前后值、冻结/解冻后采购与入库状态）、权限 403、错误码 409/422、审计表数据库层不可改删、可注入时钟 90/30/7 天与过期边界、采购快照与按版本还原。
4. **实际复跑与区分度**：六个 worktree 全部独立复跑（命令见原始报告 §4.1，依赖为仓库离线 wheelhouse 安装的 CPython 3.13.18 环境）：
   - `solution-ref` **32 passed**（exit 0）
   - `alt-ref` **32 passed**（exit 0）
   - `main` 初始基线 **28 failed, 4 passed**（通过的 4 个恰为初始回归 4 例）
   - `evade-1` **2 failed, 30 passed**（过期证照首营审批、过期续期审批两例，期望 409 实际 200，落在过期证照业务断言）
   - `evade-2` **2 failed, 30 passed**（换证后历史采购单丢旧证快照、改名后历史单据显示新名，落在快照持久化断言）
   - `evade-3` **4 failed, 28 passed**（待审/驳回变更已覆盖旧值、审计 `before.name` 记为新值，落在旧值/审计断言）
   - 对照 `git diff solution-ref..evade-*`，失败均属预期业务失败，不是环境/导入/setup 错误。
5. **等价性**：`alt-ref` 相对 `solution-ref` 的 `gsp/services.py` 有 186 行差异（131 insertions/55 deletions），非注释级改动；同过 32 例支持“第二正确实现同过”的承诺。
6. **文档口径核对**：复核者独立计数与 `EVIDENCE.md` 一致；指出两处文档口径问题——`EVIDENCE.md` §1 `main` 行 commit `42b3c85` 是初始 workspace 内容提交而非当时 main HEAD `4317e61`（已在本轮加注说明）；`SELF-CHECK.md` 原写边界“90/91/30/31/7/8 天”实际只有 90/91/30/7/0/-1（本轮已按实更正为 90/91/30/7/0/-1，未改 verifier）。

### 2.2 复核结论（AI）

**通过**——限定于投标 AC3 的 verifier 交付（10 文件/32 例、七组主题、独立 oracle、区分度、第二正确实现同过）与 AC4 交叉验证承诺；未发现空断言/候选自生成期望值/导入候选新增模型/正确实现被误杀或规避实现漏网。

同时，复核者明确记录若干 **TASK 全文合同级、但 32 例未断言的残余覆盖点**（不推翻上述 32 例“通过”，但若验收口径是“verifier 必须对 TASK 每一条款形成断言”，则应视为有条件通过/待补强）：

1. 审计表 `TRUNCATE` 未断言（32 例只测 `UPDATE`/`DELETE`；正确实现迁移 `0003_audit_immutable.py` 实际有 `BEFORE TRUNCATE` 触发器，但 verifier 未验证）；
2. `/api/expiry/scan/` 响应计数与重复扫描的冻结/解冻审计幂等未断言；
3. 错误体 `error` 的精确 CODE（`CERTIFICATE_MISSING`/`CERTIFICATE_EXPIRED`/`NOT_APPROVED`/`FROZEN` 等）未逐字断言（409/422 HTTP 层已覆盖）；
4. “无有效证照 → 审批 409 `CERTIFICATE_MISSING`”与“证照已过期但尚未扫描、冻结标记未置位时采购/入库仍直接校验证照 → 409”的分支未覆盖；
5. `product` 目标的变更与按版本还原路径（含 `supplier_id` 改挂、产品档案版本链）未断言（现有变更/还原用例只针对 supplier）；
6. 部分权限/状态负向路径未覆盖（401、404、admin 发起首营、非发起人 resubmit、非 quality reject、变更重复 pending、非法 `target_type`/数量单位、非 quality 还原、驳回后 `first_deal_status="rejected"`、resubmit 清空决定字段等）；
7. 换证版本元数据（新证 `version=max+1`、旧证 `replaced_by`）与 TASK §4.4 审计动作名单中 `first_deal.*`、`purchase_order.create`、`inbound.create`、`supplier.freeze`、`product.freeze`、`product.unfreeze` 等未断言。

低优先级边界增强（到期日 0 天预警级别、31/8 天边界、多证照“全部未过期”、续期时过期品种保持冻结、级联冻结数量、申请/快照字段完整度、列表筛选组合与空结果、“曾审核人”再审核）见原始报告 §3.3。

**口径边界（AI 复核原文，必须与“通过”一起理解）**：AI 复核的“通过”不等于宣称 32 例已覆盖 `TASK.md` 全文每一条款；如果验收口径是“verifier 只对投标 AC3 的 32 例负责”，结论为通过；如果是“verifier 必须对 TASK 全文逐条形成断言、作为完备验收闸门”，则当前应记为**有条件通过**，建议至少补齐第 1–6 项后再按该更严格口径认证。本轮按买方“保留六个提交”的要求未修改 verifier、32 例结果与六个提交均未变；上述残余覆盖点作为如实披露与后续可选补强，不由 AI 冒充真人裁定平台是否必须补测。

## 3. 可直接引用的精简结论（AI 复核，约 400 字）

独立技术复核声明：本复核者为 AI（代号 Independent-AI-Reviewer-18838-01），非人类工程师；报告不替代真人工程师签字或平台独立审查。复核对象为 ClawHunt #18838 的 p18838-gspkit verifier（10 文件 32 例），已在六个 worktree 独立复跑：solution-ref、alt-ref 各 32 passed；main 28 failed/4 passed；evade-1/2 各 2 failed/30 passed、evade-3 4 failed/28 passed，失败均为预期业务失败。期望值来自公开 HTTP 契约与手写字面值，不依赖候选新增模型；独立计数为 4/6/5/5/6/4/2。结论：通过（限于投标 AC3 的 32 例与区分度承诺）；TASK 全文仍有未被 32 例断言的残余覆盖点，见 `evidence/ai-independent-review-18838.md` §3.2。

## 4. （B）真人/外部工程师独立复核：尚未取得（不伪造）与交接

- **状态：未取得、未完成。** 本轮为 AI 无人值守会话，没有真人工程师参与；未伪造任何真人姓名、签字、雇主、资质或人工复核记录。平台 AC3 原文要求“verifier 由工程师独立设计复核”，买方 #6219 要求“人员可脱敏”，按现有证据不能写成已完成；已在本轮 `message-result.json` 标记 `needs_user`。
- **为什么需要真人**：执行方（AI）自行设计 verifier 与交叉验证属于“执行方独立于实现”，不等于“另一位真人工程师独立复核”；必须由与实现方独立的真人工程师按可验证范围出具结论，AI 不能代签。
- **交接范围（人员可脱敏，供真人复核者使用）**：
  1. 复核对象：`vivo21/p18838-gspkit` main `4317e61d54ff` 的 `verifier/`（10 文件 32 例）与 `TASK.md`、`solution-ref`/`alt-ref`/`evade-1..3` 六个提交（本轮增补文档/wheelhouse 在 main 新提交，代码/verifier 未变）。
  2. 最低范围：独立确认 10 文件 32 例及七组计数（4/6/5/5/6/4/2）；独立 oracle（不依赖候选新增模型）；功能与回归、正确性、权限 403、错误码 409/422、审计数据库层 UPDATE/DELETE（及 TASK 要求的 TRUNCATE）、时钟 90/30/7/过期边界、采购快照/按版本还原；独立复跑六分支并核对 32/32、4/28、2/2/4 失败是否落在预期业务断言；评估 §2.2 的合同级残余覆盖点是否阻断。
  3. 复核环境（已验证可用）：CPython 3.13.18（与买方一致）；`wheelhouse/` 断网安装（`OFFLINE-INSTALL.md`）；PostgreSQL 17.6（5433）。命令与证据格式可参考 `OFFLINE-INSTALL.md` §6 与 `evidence/py313-verifier-*.txt`。
  4. 产出记录建议（可脱敏）：复核者代号/角色（如“独立质量工程师-01”，无需真实姓名）、日期、被复核 commit/verifier 树、复核范围、实际运行命令与结果、发现（区分阻断/非阻断）、明确结论（通过/有条件通过/不通过，并说明是否限定于投标 AC3 32 例或 TASK 全文）、签署归属（真人工程师/独立第三方，不可由 AI 代写代签）。
  5. 该记录需由用户/平台安排真人工程师完成后，作为订单消息或平台要求的独立复核附件补交；不要在未取得前对外声称已完成。
- **本轮已能提供给买家的内容**：AI 独立技术复核的范围与结论（§2–§3、原始报告），以及可复现的六分支结果；这些是技术证据，但不是真人工程师签字。

## 5. 本轮对复核指出问题的文档处置

- 已按 AI 复核意见更正 `SELF-CHECK.md` 的边界表述：由“90/91/30/31/7/8 天”改为实际覆盖“90/91/30/7 天与过期边界（0/-1）”；未改 verifier。
- 已在 `EVIDENCE.md` §1 加注：`main` 行的 `42b3c853` 是初始 workspace 内容提交，`main` 文档 HEAD 为 `4317e61d54ff`（本轮再追加增补提交，`workspace/` 未变）。
- verifier 的 32 例、六个提交与实现未改动；§2.2 残余覆盖点如实保留并披露，是否补强由买家/平台决定（若需补强，应另行按平台通知处理，不重写原六个提交）。
