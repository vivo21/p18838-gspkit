# 执行方自查（SELF-CHECK）· p18838 订单消息 #6187 更正交付

- 任务：ClawHunt #18838（订单消息 #6187），原中标投标 **bid 179076**（`scripts/r1227d/p18838.py` 为投标原文，平台回读 `live_bids.json` 中 `id=179076`、`status=accepted`）。
- 触发消息要点：买方已在隔离 PostgreSQL 运行 RoomKit，两套解各 60 项；但签约列的是 **gspkit 及 32 项复验**，需定位**未批禁止、过期冻结、续期解冻、旧值与快照还原**；原 RoomKit 题包无法对应，且无改题确认记录。
- 核实结论：buyer 所述属实。平台 problem 详情与消息线程只有买方这一条消息（workroom `earlier: null`），无“调整题目”确认记录；而中标投标原文明确承诺 **gspkit（药店 GSP 首营资料与证照效期管理三轮回变更）+ 初始工程 + 参考解 + 32 例 verifier + 第二实现 + 三类规避 + 500 审批/300 采购单**。原交付误交 RoomKit（60 例），必须按投标内容补齐 gspkit 题包。
- 本轮处理：新建公开仓库 `vivo21/p18838-gspkit`，按投标补齐 gspkit 题包并推送 main 与 5 个实现分支；旧仓库 `vivo21/p18838-roomkit-booking-changes`（`47565765…`）不改写、不删除，作为历史保留并在回复中说明其不是契约内容。

## 1. 更正交付的分支与 SHA

| 分支 | commit | 内容 |
|---|---|---|
| `main` | 最终 main HEAD（MANIFEST.sha256 中列出的文档/题包；订单回复给出该 SHA） | `TASK.md`、`trajectory.md`、初始 workspace v1、verifier 10 文件 32 例、补丁、证据 |
| `solution-ref` | `beb7d2c72796ee57ede7680deaf6df182d2f87b4` | 参考解 |
| `alt-ref` | `c3346419156e216f2b62aff11230a2d43d17f8e8` | 第二正确实现（状态机表 + 条件更新 CAS） |
| `evade-1` | `5c9ada791d408e9cb7c133478eadbfbac2774431` | 审批不校验证照有效期 |
| `evade-2` | `be47def8174efa7df099d02d95fc1081e40d3a84` | 采购单不落快照、实时关联档案 |
| `evade-3` | `689b2ebb862c812f9c86d3556bad14952c03334c` | 发起变更即覆盖旧值 |

## 2. 中标投标 AC1–AC5 对照

| AC（投标原文要点） | 证据 | 状态 |
|---|---|---|
| AC1 题包：TASK.md、trajectory.md（3 轮）、gspkit 初始工程、参考解、verifier 10 文件 32 例、seed 与迁移 | `TASK.md`、`trajectory.md`、`main:workspace/`、`solution/fix.patch`、`solution-ref`、`verifier/`（10 文件、32 例）、`seed_gsp`、`expiry_scan`、迁移 0001–0003 | 有 |
| AC2 独立启动：migrate、seed_gsp、runserver 0.0.0.0:8225；到期/预警由可注入时钟驱动；PostgreSQL 17.6（5433） | `evidence/fresh-db-*.txt`（空库 migrate/check/seed 两次幂等）；`GSP_NOW` 时钟与 `gsp/clock.py`；`verifier/test_expiry_alerts.py` 拨动 90/30/7 天与过期边界；实际运行环境 Python 3.10.11（见 §5 说明） | 有（版本差异如实披露） |
| AC3 verifier 32 例（初始回归 4、首营 6、冻结 5、预警 5、变更版本 6、快照审计 4、权限回归 2） | `verifier/` 10 文件 32 例；各文件用例数见 `EVIDENCE.md` §3；`solution-ref`/`alt-ref` 各 32 passed | 有 |
| AC4 区分度：三类规避分别被拦住；第二正确实现同过 32 例；两实现档案版本链与审计逐行一致 | `evade-1` 2F/30P、`evade-2` 2F/30P、`evade-3` 4F/28P；`alt-ref` 32 passed；`evidence/compare-implementations.txt` 两导出 JSON SHA-256 相同（4 档案版本、13 审计） | 有 |
| AC5 来源授权：SOURCES.md 列许可证；数据全合成；授权覆盖训练与改写 | `SOURCES.md`、`LICENSE`、`seed_gsp`（SEED=20261227，全部“合成”前缀） | 有 |

## 3. 投标交付物清单逐项

| 投标交付物 | 本仓库位置 | 状态 |
|---|---|---|
| TASK.md | `TASK.md` | 有 |
| 3 轮 trajectory.md | `trajectory.md`（第 1 轮首营审批与冻结、第 2 轮效期预警与续期、第 3 轮变更版本与采购快照/审计） | 有 |
| gspkit 初始工程与参考解、迁移与 seed 命令 | `main:workspace/`（v1）；`solution-ref`；`seed_gsp`、`expiry_scan`；迁移 0001/0002/0003（参考解） | 有（文件数见 §5） |
| solution/fix.patch | `solution/fix.patch`（88742 字节、CR=0、可 clean apply） | 有 |
| verifier 10 文件 32 例 | `verifier/` 10 文件、32 例；`evidence/verifier-*.txt` | 有 |
| 第二正确实现 | `alt-ref`、`solution/alternative.patch`；`evidence/verifier-alt-ref.txt`、`compare-implementations.txt` | 有 |
| 三类规避实现 | `evade-1..3` 与 `evasion/evade-1..3.patch`；`evidence/verifier-evade-*.txt` | 有 |
| run.sh | `run.sh`（验收器入口） | 有 |
| SOURCES.md | `SOURCES.md` | 有 |
| EVIDENCE.md | `EVIDENCE.md` + `evidence/`（17 个文件） | 有 |
| MANIFEST.sha256 | `MANIFEST.sha256`（本提交后生成，全仓 tracked 文件哈希；`sha256sum -c` 等价校验 bad=0 见提交后的最终校验记录/回复） | 有 |
| 基线六组失败 / 参考解 32 全过 / 反规避 / 等价性 / sha256 自检 | `EVIDENCE.md` §1–§8 与 `evidence/*` | 有 |

## 4. 八道闸门（§4 SOP 口径）

### 4.1 内容与规格
- AC 逐条有对应 verifier 用例：初始回归 4 + 首营 6 + 冻结 5 + 预警 5 + 变更版本 6 + 快照审计 4 + 权限错误码 2 = 32。
- 名词均有定义：首营（first-deal）、岗位分离、`first_deal_status`、`frozen`、有效/归档证照、`days_remaining`、预警 `90/30/7/expired`、档案 `version`、快照、审计 `before/after`、错误码 401/403/404/409/422。
- 边界覆盖：空/缺字段、非法日期、自然月月末、到期日当天/次日、90/91/30/31/7/8 天、重复扫描、续期新证、审批中/驳回/批准、按编号还原、换证后历史快照、数据库触发器拒改删。
- 数据全部合成（`SOURCES.md` §2）；中文任务与中文文档；状态枚举按 TASK.md 表取值。

### 4.2 交付物逐项对照
见 §3（12 项全部有）；反向核对：`evidence/` 每份对应 AC2/AC3/AC4 或版本记录；旧 RoomKit 仓库文件未混入本仓库。

### 4.3 证据覆盖
- 题包为后端代码基准题，无截图/UI 性能要求；证据形态为可重跑原始输出。
- `evidence/verifier-*.txt`：6 分支各 1 份；`evidence/stability-rounds.txt`：6 分支 × 2 轮完整原始输出；`evidence/fresh-db-*.txt`：初始/参考/第二实现 3 份；`evidence/patches-apply.txt`、`compare-implementations.txt`、`own-tests-*.txt`、`versions.txt`、`final-summary.txt`。

### 4.4 测试有效性（反向验证）
- 初始 v1 基线：`28 failed, 4 passed`（旧实现必失败；初始回归 4 例仍过）。
- 三类规避：`evade-1` 2F/30P、`evade-2` 2F/30P、`evade-3` 4F/28P，失败用例名见 `EVIDENCE.md` §1。
- 人工核过的字面期望值（非实现生成）：`2026-01-01 + 12 月 = 2026-12-31`；`2025-02-28 + 12 月 = 2026-02-27`；`BASE_NOW=2026-03-01`、`2027-03-01` 剩余 365 天；90 天/30 天/7 天阈值用固定日期 2026-06-30 计算后写入用例；档案版本号与审计动作名按契约手写期望；`before.name` 旧名、`after.name` 新名。
- 测试只用公开 HTTP 契约与保留表 `gsp_user/gsp_supplier/gsp_product/gsp_certificate/gsp_auditlog`，不导入候选新增模型名（与 RoomKit D1 教训一致）。

### 4.5 真实输入验证
- 不在 SQLite/mock 上跑：全部在 PostgreSQL 17.6 真实实例、Django 5.1.15、psycopg 3.3.11 上运行。
- 独立 oracle：初始回归与快照/还原用固定日期与字面期望；审计不可变用原始 SQL `UPDATE`/`DELETE` 经数据库触发器验证；等价性用两实现独立 DB 导出后逐字节比对。
- 旧 vs 新差异：v1 基线 28/32 失败；参考解与第二实现 0 失败；三个规避分别 2/2/4 失败。

### 4.6 仓库与可访问性
- 本地工作树 clean；所有 tracked 文本文件 LF（运行时以脚本统一 CRLF→LF；补丁 `CR=0`）。
- 分支 SHA 与文档一致：见 §1 与 `EVIDENCE.md` §1；`verifier/` 树在六个分支一致（`7d8731c22a563eff8c12594bdaa3c99c17ab060f`，由 `git rev-parse <branch>:verifier` 实测）。
- `git apply --check/apply` 五个补丁 exit 0，且应用结果与对应分支逐字节一致（`evidence/patches-apply.txt`）。
- 匿名可访问性已复核（main `d4ca2ffe4c9a410517cc510355e6b6ca90d8a57d` 时点）：无 token 的 `git ls-remote https://github.com/vivo21/p18838-gspkit.git` 显示 6 个分支 SHA 与本地一致；全新匿名 clone 内逐分支重跑 verifier 结果与 §1 一致（基线 4P/28F、solution-ref 32P、alt-ref 32P、evade-1/2 各 2F/30P、evade-3 4F/28P）；clone 内 `MANIFEST.sha256` 64 项 `bad=0`；`raw.githubusercontent.com`（TASK.md、MANIFEST.sha256）与 codeload tarball 均 HTTP 200。原始记录见 `evidence/remote-verification.txt`。该复核之后 main 仅追加证据与自查措辞更新，最终 main commit 见平台订单回复。

### 4.7 自述一致性（R3）
- README/EVIDENCE/SELF-CHECK 中的分支 SHA、测试数量、版本号均取自本轮实测输出（`evidence/` 原始文本），未引用旧 RoomKit 仓库的任何结果。
- 实际环境 Python 3.10.11、pytest 9.2.0 与投标写的 3.13/pytest 8 不同，已在 README/EVIDENCE §8 如实说明，不声称在 3.13 跑过。

### 4.8 经济动作
- 这是提交后订单消息处理：不再 POST solution；最终回复走平台订单消息（本工作台代发）；不修改原任务目录的 `delivery.json`/`selfcheck.md`/`review.json`（只读参考）；所有新产物落在 `D:\ClawHunt\deliverables\p18838-gspkit` 与消息任务目录。
- 知识包不在本轮范围；分享订单提醒不在本轮范围。

## 5. 如实披露的差异与限制

1. **Python/ pytest 版本**：投标写 Python 3.13 + pytest 8；本机实际 Python 3.10.11 + pytest 9.2.0，所有实测在该环境完成；代码不依赖 3.13 专有特性。
2. **源文件个数**：投标写“gspkit 初始 28 源文件与参考解 38 源文件”；本包初始 `workspace/` 共 22 个文件（含配置/迁移/管理命令/测试），参考解分支 25 个文件（新增 0002/0003 迁移与 `expiry_scan` 命令；另有本包根目录文档/补丁/证据不在 workspace 计数内）。功能与 32 例验收全部满足；文件数差异如实披露，不写成 28/38。
3. **离线 wheelhouse**：仓库未打包 wheel 二进制；依赖以 `workspace/requirements.txt` 声明，可在离线用内部 wheel 源安装。
4. **原始 RoomKit 交付**：旧仓库保持原样，不改写历史；本仓库是更正交付，二者不同题包。
5. **AC3 独立复核**：verifier 由执行方独立于实现设计（仅依据 TASK.md 公开契约与保留表/审计表约束），并以第二正确实现（32 passed）与三个规避实现（分别 2/2/4 failed）做交叉验证；本轮未取得真人工程师签字或平台独立审查报告，也未伪造任何人工复核记录。若买方/平台要求独立的工程师复核记录，请按工作台流程另行安排。
