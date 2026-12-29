# p18838-gspkit · 药店 GSP 首营资料与证照效期管理三轮回需求变更（Django + PostgreSQL）

> ClawHunt 问题 #18838（订单消息 #6187）的**更正交付**：中标投标（bid 179076）承诺的是 `gspkit` 与 32 例复验，原交付误为 RoomKit（会议室预约，60 例，见旧仓库 `vivo21/p18838-roomkit-booking-changes` @ `47565765e1a0d77bd9d291e11c24db16a91b2f65`，仅作历史保留、不是本单契约内容）。本仓库是按中标投标补交的 gspkit 题包：32 例复验、初始工程、参考解、第二正确实现、三个规避实现、三轮 trajectory、来源授权与实测证据。
>
> **订单消息 #6219 增补**：按 AC2 补充离线 wheelhouse（`wheelhouse/`、`OFFLINE-INSTALL.md`），在 CPython 3.13.18 + PostgreSQL 17.6 下用离线安装的依赖重跑六分支 32 例并记录证据；按买方要求补充投标 28/38 与当前 22/25 个文件的功能对应（`FILE-MAPPING.md`）；补充 AC3 独立技术复核范围与结论（`AC3-REVIEW.md`，其中明确标注 AI 独立复核不是真人工程师签字，真人复核尚未取得、未伪造）。本轮只在 main 上追加提交，原有六个提交均保留；`solution-ref`/`alt-ref`/`evade-1..3` 分支指针未变。

## 1. 仓库内容

```
TASK.md                     完整任务书与 API/错误码契约（32 例验收口径）
trajectory.md               三轮需求变更轨迹
workspace/                  初始工程 v1（建档/证照/到期日；无审批/冻结/预警/版本/快照/审计）
verifier/                   独立验收器：10 个文件、32 个用例
solution/fix.patch          参考解补丁（相对初始 workspace）
solution/alternative.patch  第二正确实现补丁（状态机表驱动 + 对照条件更新）
evasion/evade-1..3.patch    三个规避实现补丁（应被验收器拦住）
run.sh                      验收器入口脚本
SOURCES.md                  依赖、许可证、合成数据与授权边界
EVIDENCE.md                 实测命令、原始输出与逐条 AC 证据索引
SELF-CHECK.md               交付自查（八道闸门）
MANIFEST.sha256             全仓 tracked 文件 SHA-256 清单
evidence/                   原始运行记录（verifier/fresh-db/补丁应用/等价性/版本）
LICENSE                     MIT
OFFLINE-INSTALL.md          AC2 离线 wheelhouse：适用平台、版本清单、校验值、断网安装步骤
FILE-MAPPING.md             投标 28/38 与当前 22/25 个文件的功能对应
AC3-REVIEW.md               AC3 独立复核范围与结论（AI 技术复核；真人工程师复核缺口与交接）
wheelhouse/                 CPython 3.13 x86_64 离线依赖 wheel、requirements.lock.txt、SHA256SUMS
```

## 2. 分支与 commit

| 分支 | commit | 内容 |
|---|---|---|
| `main` | 以平台订单回复与本仓库最终 main HEAD 为准（`git rev-parse main`） | 题包文档 + 初始 workspace + verifier + 补丁 + 证据 |
| `solution-ref` | `beb7d2c72796ee57ede7680deaf6df182d2f87b4` | 参考解（审批/冻结/预警/变更版本/采购快照/只增审计） |
| `alt-ref` | `c3346419156e216f2b62aff11230a2d43d17f8e8` | 第二正确实现（状态机转移表 + 条件更新 CAS） |
| `evade-1` | `5c9ada791d408e9cb7c133478eadbfbac2774431` | 审批只改状态不校验证照有效期 |
| `evade-2` | `be47def8174efa7df099d02d95fc1081e40d3a84` | 采购单不落快照、展示实时关联档案 |
| `evade-3` | `689b2ebb862c812f9c86d3556bad14952c03334c` | 发起变更即覆盖旧值 |

`main` 上的补丁可直接应用到 `main` 的 `workspace/`，应用后与对应分支 `workspace/` 逐字节一致（见 `evidence/patches-apply.txt`）。

## 3. 环境与运行（实测版本）

- **中标投标承诺环境（本轮已实测）**：Windows x86_64；Python **3.13.18**；Django **5.1.15**；psycopg **3.3.11**；pytest **8.4.2**；pytest-django **4.11.1**；PostgreSQL **17.6**（127.0.0.1:5433）。Linux x86_64 的 manylinux wheel 已随包提供并完成目标平台解析，本轮未在 Linux 实际运行。
- **离线 wheelhouse**：`wheelhouse/`（CPython 3.13 x86_64；Windows 实测，Linux manylinux 已提供），固定版本见 `wheelhouse/requirements.lock.txt`（13 个发行包），校验值见 `wheelhouse/SHA256SUMS`（16 项）；适用平台、版本清单、校验值与断网安装步骤见 `OFFLINE-INSTALL.md`。六分支 3.13.18 实跑证据见 `evidence/py313-verifier-*.txt`。
- **历史实测（首轮 12-29）**：Python 3.10.11、pytest 9.2.0 的原始记录仍保留在 `evidence/verifier-*.txt` 等旧证据中，未改写；本轮新增验证未覆盖或删除旧证据。代码在 3.10/3.13 均可运行。
- 数据库连接只从环境变量读取（仓库与证据不含口令）：`GSP_DB_NAME`、`GSP_DB_USER`、`GSP_DB_PASSWORD`（或 `PGPASSWORD`）、`GSP_DB_HOST`、`GSP_DB_PORT`。
- 可注入时钟：`GSP_NOW`（ISO8601，带时区）。
- 依赖来源：`workspace/requirements.txt` 声明范围；离线安装使用 `wheelhouse/requirements.lock.txt`（精确版本）并配合 `wheelhouse/SHA256SUMS` 校验。原始 `requirements.txt` 未改动。

参考解分支完整复验步骤（示例）：

```bash
git clone https://github.com/vivo21/p18838-gspkit
cd p18838-gspkit
git checkout solution-ref
export GSP_DB_HOST=127.0.0.1 GSP_DB_PORT=5433 GSP_DB_USER=postgres GSP_DB_PASSWORD='<你的本地口令>'
export GSP_VERIFY_DB_NAME=gspkit_verify
python verifier/run_verifier.py --candidate workspace
```

其它分支替换 `git checkout` 的分支名即可；初始基线用 `main`（其 `workspace/` 为 v1）。

新建空库后的迁移/演示数据命令（在 `workspace/` 下）：

- `python manage.py migrate`
- `python manage.py check`
- `python manage.py seed_gsp`（参考解/第二实现：60 供应商 / 300 品种 / 800 证照 / 500 审批 / 300 采购单；重复运行计数不变）
- `python manage.py runserver 0.0.0.0:8225`

## 4. 复验结果（最终 SHA，实测两轮一致）

| 分支 | verifier 结果 |
|---|---|
| `main`（初始 v1） | 4 passed, 28 failed |
| `solution-ref` | **32 passed** |
| `alt-ref` | **32 passed** |
| `evade-1` | 2 failed, 30 passed |
| `evade-2` | 2 failed, 30 passed |
| `evade-3` | 4 failed, 28 passed |

原始输出在 `evidence/verifier-*.txt` 与 `evidence/stability-rounds.txt`；两套正确实现同场景导出的档案版本链与审计记录逐字节一致（`evidence/compare-implementations.txt`：4 条档案版本、13 条审计，忽略时间戳，SHA-256 相同）。

**订单消息 #6219 后新增复跑（CPython 3.13.18 + 离线 wheelhouse）**：同一六个提交在 `workspace/` 上重跑，结果与上表完全一致（`solution-ref` 32 passed、`alt-ref` 32 passed、`main` 4 passed/28 failed、`evade-1` 2 failed/30 passed、`evade-2` 2 failed/30 passed、`evade-3` 4 failed/28 passed），原始输出在 `evidence/py313-verifier-*.txt`；空库 migrate/check/seed 两次幂等与 runserver `/api/health` 证据见 `evidence/py313-fresh-db-solution-ref.txt`、`evidence/py313-runserver-health.txt`。

匿名可访问性复核（首轮 main `d4ca2ffe4c9a410517cc510355e6b6ca90d8a57d` 时点）：无 token 的 `git ls-remote` 显示 6 个分支 SHA 与本地一致；全新匿名 clone 内逐分支重跑 verifier，结果与上表一致；clone 内 `MANIFEST.sha256` 64 项 `bad=0`；`raw.githubusercontent.com` 与 codeload tarball 均 HTTP 200。详见 `evidence/remote-verification.txt`。该记录保持为历史；本轮新 commit 的匿名 clone/校验结果见平台回复与工作台证据。

## 5. 买方点名的四项断言 → 测试路径（`solution-ref`/`alt-ref` 均通过）

| 断言 | 测试路径（`verifier/test_*.py::用例`） | 关键期望 |
|---|---|---|
| 未批禁止 | `test_first_deal.py::test_unapproved_supplier_blocks_purchase_order`、`test_first_deal.py::test_unapproved_product_blocks_inbound` | 未通过首营 → 采购单/入库单 409；批准后 201 |
| 过期冻结 | `test_freeze.py::test_expired_certificate_freezes_supplier_and_products`、`test_freeze.py::test_frozen_supplier_blocks_purchase_order`、`test_freeze.py::test_frozen_product_blocks_inbound` | 过期次日扫描后供应商冻结并级联品种；采购/入库 409 |
| 续期解冻 | `test_freeze.py::test_unfreeze_requires_renewal_approval`、`test_freeze.py::test_unfreeze_restores_purchase_and_inbound` | 仅上传新证不解冻；质量负责人审核通过（新证有效）才解冻并恢复采购/入库 |
| 旧值与快照还原 | `test_change_versions.py::test_pending_change_keeps_old_value`、`test_change_versions.py::test_approved_change_uses_new_version_for_new_orders`、`test_change_versions.py::test_restore_archive_version_by_number`、`test_purchase_audit.py::test_purchase_order_stores_archive_version_snapshot`、`test_purchase_audit.py::test_later_change_does_not_alter_historical_order_display` | 审批中旧值/旧版本继续有效；批准后新单用新版本；按编号还原归档版本；历史采购单展示下单时快照不变 |

另有 `test_change_versions.py::test_archived_certificate_is_queryable` 覆盖旧证归档可查；`test_first_deal.py::test_quality_can_approve_valid_certificate` 同时断言过期证照不得批准；`test_purchase_audit.py::test_audit_records_before_after_and_actor` 与 `test_audit_is_immutable` 覆盖审计前后值/操作人与数据库层不可改删。

## 6. 对应中标投标（bid 179076）的交付物

| 投标承诺 | 本仓库位置 |
|---|---|
| TASK.md、trajectory.md（3 轮） | `TASK.md`、`trajectory.md` |
| gspkit 初始工程与参考解（迁移与 seed 命令） | `main:workspace/`；`solution-ref` / `solution/fix.patch`；`seed_gsp`、`expiry_scan` 命令 |
| solution/fix.patch | `solution/fix.patch` |
| verifier 10 文件 32 例 | `verifier/`（10 文件、32 例） |
| 第二正确实现 | `alt-ref` 分支、`solution/alternative.patch` |
| 三类规避实现 | `evade-1`、`evade-2`、`evade-3` 分支与 `evasion/*.patch` |
| run.sh | `run.sh` |
| SOURCES.md、EVIDENCE.md、MANIFEST.sha256 | 同名文件 |
| 基线六组失败、参考解 32 例全过、反规避、等价性、sha256 自检 | `evidence/` 各文件与 `EVIDENCE.md` |

## 7. 订单消息 #6219 增补对应

| 买方要求 | 交付位置 | 证据 |
|---|---|---|
| 按中标 AC2 补充离线 wheelhouse 或指出原包位置，并给出适用平台、版本清单、校验值和断网安装步骤 | `wheelhouse/`（14 个 wheel + `requirements.lock.txt` + `SHA256SUMS` + `README.md`）、`OFFLINE-INSTALL.md` | `evidence/wheelhouse-checksums.txt`（16 项 bad=0）、`evidence/wheelhouse-install-py313.txt`（CPython 3.13.18、`--no-index` 离线安装成功）、`evidence/wheelhouse-linux-resolution.txt`（manylinux2014 目标解析）、`evidence/py313-verifier-*.txt` |
| 说明投标 28/38 项与当前 22/25 个文件的功能对应，无需凑数拆分 | `FILE-MAPPING.md` | `evidence/file-count-mapping.txt`（main 22 / solution-ref 25、8 个文件被触及）；32 例结果见 `evidence/py313-verifier-*.txt` |
| 补 AC3 独立工程师复核范围和结论，人员可脱敏 | `AC3-REVIEW.md` | `evidence/ai-independent-review-18838.md`（AI 独立技术复核原始报告）；真人工程师复核尚未取得，未伪造，交接见 `AC3-REVIEW.md` §4 |
| 保留六个提交，不重写历史 | 原 main `4317e61d54ff`、`solution-ref beb7d2c`、`alt-ref c334641`、`evade-1 5c9ada7`、`evade-2 be47def`、`evade-3 689b2eb` 均保留；main 仅在其上追加新提交 | `git log --oneline`、平台回复中的新 main SHA 与匿名复核记录 |
