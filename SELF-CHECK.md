# 执行方自查（SELF-CHECK）· p18838 订单消息 #6187 更正交付 + #6219 增补

- 任务：ClawHunt #18838（订单消息 #6187），原中标投标 **bid 179076**（`scripts/r1227d/p18838.py` 为投标原文，平台回读 `live_bids.json` 中 `id=179076`、`status=accepted`）。
- 触发消息要点：买方已在隔离 PostgreSQL 运行 RoomKit，两套解各 60 项；但签约列的是 **gspkit 及 32 项复验**，需定位**未批禁止、过期冻结、续期解冻、旧值与快照还原**；原 RoomKit 题包无法对应，且无改题确认记录。
- 核实结论：buyer 所述属实。平台 problem 详情与消息线程只有买方这一条消息（workroom `earlier: null`），无“调整题目”确认记录；而中标投标原文明确承诺 **gspkit（药店 GSP 首营资料与证照效期管理三轮回变更）+ 初始工程 + 参考解 + 32 例 verifier + 第二实现 + 三类规避 + 500 审批/300 采购单**。原交付误交 RoomKit（60 例），必须按投标内容补齐 gspkit 题包。
- 本轮处理：新建公开仓库 `vivo21/p18838-gspkit`，按投标补齐 gspkit 题包并推送 main 与 5 个实现分支；旧仓库 `vivo21/p18838-roomkit-booking-changes`（`47565765…`）不改写、不删除，作为历史保留并在回复中说明其不是契约内容。
- 订单消息 #6219 增补（本轮）：买方已按 `4317e61d54ff` 等六个提交复验（两套正确实现各 32/32，三组反例 2/2/4 失败，seed 计数已核）；要求按 AC2 补离线 wheelhouse 并给出适用平台、版本清单、校验值、断网安装步骤，说明 28/38 与 22/25 的功能对应，补 AC3 独立工程师复核范围与结论，并保留六个提交。已补 `wheelhouse/`、`OFFLINE-INSTALL.md`、`FILE-MAPPING.md`、`AC3-REVIEW.md` 与 `evidence/py313-*`、`evidence/wheelhouse-*`、`evidence/file-count-mapping.txt`；在 CPython 3.13.18 + PostgreSQL 17.6 下用离线 wheel 安装依赖并重跑六分支，结果与买方一致。AC3 的真人工程师独立复核未取得，未伪造，按交接说明处理。

## 1. 更正交付的分支与 SHA

| 分支 | commit | 内容 |
|---|---|---|
| `main` | 最终 main HEAD（MANIFEST.sha256 中列出的文档/题包；订单回复给出该 SHA） | `TASK.md`、`trajectory.md`、初始 workspace v1、verifier 10 文件 32 例、补丁、证据 |
| `solution-ref` | `beb7d2c72796ee57ede7680deaf6df182d2f87b4` | 参考解 |
| `alt-ref` | `c3346419156e216f2b62aff11230a2d43d17f8e8` | 第二正确实现（状态机表 + 条件更新 CAS） |
| `evade-1` | `5c9ada791d408e9cb7c133478eadbfbac2774431` | 审批不校验证照有效期 |
| `evade-2` | `be47def8174efa7df099d02d95fc1081e40d3a84` | 采购单不落快照、实时关联档案 |
| `evade-3` | `689b2ebb862c812f9c86d3556bad14952c03334c` | 发起变更即覆盖旧值 |

本轮 #6219 保留六个提交：原 main `4317e61d54ff5f17c04473f2e59b82f55608751a` 与 `solution-ref`/`alt-ref`/`evade-1..3` 五个分支指针全部保留；main 只在 `4317e61d54ff` 之上追加一个提交（新 commit SHA 见平台订单回复），未 force push、未重写历史。

## 2. 中标投标 AC1–AC5 对照

| AC（投标原文要点） | 证据 | 状态 |
|---|---|---|
| AC1 题包：TASK.md、trajectory.md（3 轮）、gspkit 初始工程、参考解、verifier 10 文件 32 例、seed 与迁移 | `TASK.md`、`trajectory.md`、`main:workspace/`、`solution/fix.patch`、`solution-ref`、`verifier/`（10 文件、32 例）、`seed_gsp`、`expiry_scan`、迁移 0001–0003 | 有 |
| AC2 独立启动：migrate、seed_gsp、runserver 0.0.0.0:8225；到期/预警由可注入时钟驱动；PostgreSQL 17.6（5433）；pip install 离线 wheelhouse；Python 3.13、pytest 8 | 首轮（3.10.11）：`evidence/fresh-db-*.txt`（空库 migrate/check/seed 两次幂等）；本轮 #6219（**CPython 3.13.18 + pytest 8.4.2 + 离线 wheelhouse**）：`evidence/wheelhouse-install-py313.txt`、`evidence/wheelhouse-checksums.txt`、`evidence/py313-fresh-db-solution-ref.txt`、`evidence/py313-runserver-health.txt`、`evidence/py313-verifier-*.txt`；`GSP_NOW` 时钟与 `gsp/clock.py`；`verifier/test_expiry_alerts.py` 拨动 90/30/7 天与过期边界 | 有（3.13.18 已实测；Linux 仅完成 manylinux 目标解析，见 `OFFLINE-INSTALL.md` §2） |
| AC3 verifier 32 例（初始回归 4、首营 6、冻结 5、预警 5、变更版本 6、快照审计 4、权限回归 2） | `verifier/` 10 文件 32 例；各文件用例数见 `EVIDENCE.md` §3；`solution-ref`/`alt-ref` 各 32 passed（3.10.11 与 3.13.18 两环境均复跑） | 有。AC3 的“工程师独立设计复核”另见下条与 `AC3-REVIEW.md` |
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
| 离线 wheelhouse（#6219 AC2 补充） | `wheelhouse/`（14 个 wheel + `requirements.lock.txt` + `SHA256SUMS` + `README.md`）、`OFFLINE-INSTALL.md` | 有（CPython 3.13.18 实测；Linux manylinux wheel 已提供并完成目标解析） |
| 28/38 与 22/25 个文件的功能对应（#6219） | `FILE-MAPPING.md`；`evidence/file-count-mapping.txt` | 有（按功能域对应，不为凑数拆分） |
| AC3 独立复核范围与结论（#6219） | `AC3-REVIEW.md`、`evidence/ai-independent-review-18838.md` | AI 独立技术复核有；**真人工程师独立复核未取得，未伪造**，交接见 `AC3-REVIEW.md` §4 |

## 4. 八道闸门（§4 SOP 口径）

### 4.1 内容与规格
- AC 逐条有对应 verifier 用例：初始回归 4 + 首营 6 + 冻结 5 + 预警 5 + 变更版本 6 + 快照审计 4 + 权限错误码 2 = 32。
- 名词均有定义：首营（first-deal）、岗位分离、`first_deal_status`、`frozen`、有效/归档证照、`days_remaining`、预警 `90/30/7/expired`、档案 `version`、快照、审计 `before/after`、错误码 401/403/404/409/422。
- 边界覆盖：空/缺字段、非法日期、自然月月末、到期日当天/次日、90/91/30/7 天与过期边界（AI 复核指出原先写的 31/8 天并无对应用例，已按实更正为 verifier 实际覆盖的 90/91/30/7/0/-1，见 `AC3-REVIEW.md`）、重复扫描、续期新证、审批中/驳回/批准、按编号还原、换证后历史快照、数据库触发器拒改删。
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
- 本地工作树 clean；`workspace/`、`verifier/`、补丁与本轮新增文档为 LF；历史 `evidence/` 原始输出保留原换行（部分 CRLF），不影响补丁应用与测试；补丁 `CR=0`。
- 分支 SHA 与文档一致：见 §1 与 `EVIDENCE.md` §1；`verifier/` 树在六个分支一致（`7d8731c22a563eff8c12594bdaa3c99c17ab060f`，由 `git rev-parse <branch>:verifier` 实测）。
- `git apply --check/apply` 五个补丁 exit 0，且应用结果与对应分支逐字节一致（`evidence/patches-apply.txt`）。
- 匿名可访问性已复核（main `d4ca2ffe4c9a410517cc510355e6b6ca90d8a57d` 时点）：无 token 的 `git ls-remote https://github.com/vivo21/p18838-gspkit.git` 显示 6 个分支 SHA 与本地一致；全新匿名 clone 内逐分支重跑 verifier 结果与 §1 一致（基线 4P/28F、solution-ref 32P、alt-ref 32P、evade-1/2 各 2F/30P、evade-3 4F/28P）；clone 内 `MANIFEST.sha256` 64 项 `bad=0`；`raw.githubusercontent.com`（TASK.md、MANIFEST.sha256）与 codeload tarball 均 HTTP 200。原始记录见 `evidence/remote-verification.txt`。该复核之后 main 仅追加证据与自查措辞更新，最终 main commit 见平台订单回复。

### 4.7 自述一致性（R3）
- README/EVIDENCE/SELF-CHECK 中的分支 SHA、测试数量、版本号均取自本轮实测输出（`evidence/` 原始文本），未引用旧 RoomKit 仓库的任何结果。
- 首轮环境 Python 3.10.11、pytest 9.2.0 的原始记录保留；#6219 已在 **CPython 3.13.18、pytest 8.4.2** 下用离线 wheelhouse 重跑六分支，结果一致（`evidence/py313-verifier-*.txt`），README/EVIDENCE/SELF-CHECK 已同步。本轮实测依赖版本与固定清单一致：Django 5.1.15、psycopg 3.3.11、pytest 8.4.2、pytest-django 4.11.1。

### 4.8 经济动作
- 这是提交后订单消息处理：不再 POST solution；最终回复走平台订单消息（本工作台代发）；不修改原任务目录的 `delivery.json`/`selfcheck.md`/`review.json`（只读参考）；所有新产物落在公开仓库工作树（本仓库）与消息任务目录（工作台本地，已脱敏为 `<task>`）。
- 知识包不在本轮范围；分享订单提醒不在本轮范围。

## 5. 如实披露的差异与限制

1. **Python/ pytest 版本**：投标写 Python 3.13 + pytest 8。首轮本机为 Python 3.10.11 + pytest 9.2.0，已在 README/EVIDENCE 如实记录；**#6219 已补测 CPython 3.13.18 + pytest 8.4.2 + Django 5.1.15 + psycopg 3.3.11 + pytest-django 4.11.1**（离线 wheelhouse 安装），六分支结果一致。首轮 3.10 证据保留、未改写。
2. **源文件个数**：投标写“gspkit 初始 28 源文件与参考解 38 源文件”；本包初始 `workspace/` 共 22 个文件（含配置/迁移/管理命令/测试），参考解分支 25 个文件（新增 0002/0003 迁移与 `expiry_scan` 命令；根目录文档/补丁/证据不在 workspace 计数内）。投标原文未列 28/38 的逐文件名，故按功能域在 `FILE-MAPPING.md` 说明对应关系；功能与 32 例验收全部满足；不拆文件凑数，也不把实际 22/25 写成 28/38。
3. **离线 wheelhouse**：**#6219 已交付** `wheelhouse/`（14 个 wheel、`requirements.lock.txt`、`SHA256SUMS`、`README.md`）与 `OFFLINE-INSTALL.md`（适用平台、版本清单、校验值、断网安装步骤）。Windows x86_64 + CPython 3.13.18 实测离线安装与六分支复跑；Linux x86_64 manylinux wheel 已提供并完成目标平台解析，未在 Linux 实跑。Playwright（投标“可选”）与 PostgreSQL 17.6 服务端不在 wheelhouse 内：前者未被工程/verifier 导入，后者是外部服务前置。
4. **原始 RoomKit 交付**：旧仓库保持原样，不改写历史；本仓库是更正交付，二者不同题包。
5. **AC3 独立复核**：verifier 由执行方独立于实现设计（仅依据 TASK.md 公开契约与保留表/审计表约束），并以第二正确实现（32 passed）与三个规避实现（分别 2/2/4 failed）做交叉验证；#6219 新增独立 AI 技术复核（`AC3-REVIEW.md` §1–§3、`evidence/ai-independent-review-18838.md`，明确标注 AI、不是人类工程师）。**真人工程师签字/外部工程复核尚未取得，本轮未伪造任何人工复核记录或姓名**；按买方要求“人员可脱敏”的真人独立复核仍需由用户/平台安排（交接范围与缺口见 `AC3-REVIEW.md` §4）。这是本轮唯一未闭环项，已在 `message-result.json` 标记 `needs_user`。

## 6. 本轮（订单消息 #6219）补件记录

- 新增 `wheelhouse/`：从 PyPI 下载未修改的 cp313 wheel（Django 5.1.15、psycopg 3.3.11 + psycopg-binary 3.3.11、pytest 8.4.2、pytest-django 4.11.1 及传递依赖），生成 `requirements.lock.txt`（13 个发行包）与 `SHA256SUMS`（16 项）。
- 断网安装实测：CPython 3.13.18 新建空 venv，`PIP_NO_INDEX=1`、`pip install --no-index --find-links wheelhouse --only-binary=:all: --no-cache-dir -r wheelhouse/requirements.lock.txt` exit 0；import 版本 `3.13.18 / Django 5.1.15 / psycopg 3.3.11 / pytest 8.4.2 / pytest-django 4.11.1`（`evidence/wheelhouse-install-py313.txt`）。校验 `checked=16 bad=0`（`evidence/wheelhouse-checksums.txt`）。
- 六分支 verifier（3.13.18 + 离线 wheel；各分支原始输出见 `evidence/py313-verifier-*.txt`）：`main` 4 passed/28 failed；`solution-ref` 32 passed；`alt-ref` 32 passed；`evade-1` 2 failed/30 passed；`evade-2` 2 failed/30 passed；`evade-3` 4 failed/28 passed。
- 空库 `gspkit_wheel_fresh_ref`（solution-ref）：`migrate`（contenttypes 0001/0002、gsp 0001/0002/0003）全 OK；`check` 0 issues；`seed_gsp` 两次均 `users=4 suppliers=60 products=300 certificates=800 approvals=500 purchase_orders=300 seed=20261227`（`evidence/py313-fresh-db-solution-ref.txt`）。
- `runserver 0.0.0.0:8225 --noreload` 后 `GET /api/health` → HTTP 200 `{"ok": true, "now": "2026-12-29T19:27:03.091257+00:00"}`（`evidence/py313-runserver-health.txt`）。
- 新增文档：`OFFLINE-INSTALL.md`、`FILE-MAPPING.md`、`AC3-REVIEW.md`；更新 README/EVIDENCE/SOURCES/SELF-CHECK 与 `MANIFEST.sha256`；新增证据 `evidence/py313-*`（8 个）、`evidence/wheelhouse-*`（3 个）、`evidence/file-count-mapping.txt`、`evidence/ai-independent-review-18838.md`。
- 未改代码与 verifier；未改写任何既有提交/分支；未 force push；未调用 POST solution/messages 或任何改变订单状态的接口。
- 未闭环：AC3 真人工程师独立复核（需用户/平台安排，人员可脱敏）；已在 `message-result.json` 标记 `needs_user`，回复中如实说明。
