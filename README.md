# p18838-gspkit · 药店 GSP 首营资料与证照效期管理三轮回需求变更（Django + PostgreSQL）

> ClawHunt 问题 #18838（订单消息 #6187）的**更正交付**：中标投标（bid 179076）承诺的是 `gspkit` 与 32 例复验，原交付误为 RoomKit（会议室预约，60 例，见旧仓库 `vivo21/p18838-roomkit-booking-changes` @ `47565765e1a0d77bd9d291e11c24db16a91b2f65`，仅作历史保留、不是本单契约内容）。本仓库是按中标投标补交的 gspkit 题包：32 例复验、初始工程、参考解、第二正确实现、三个规避实现、三轮 trajectory、来源授权与实测证据。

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

- Windows；Python **3.10.11**（投标写的是 3.13；代码只使用 3.10+ 通用语法，未使用 3.13 专有特性，实测环境如实记录）；Django 5.1.15；psycopg 3.3.11；pytest 9.2.0；pytest-django 4.11.1；PostgreSQL **17.6**（127.0.0.1:5433）。
- 安装依赖：在 `workspace/` 下 `pip install -r requirements.txt`（或自带离线 wheel 源安装）。本仓库未提交 wheelhouse 二进制，依赖版本以 `requirements.txt` 为准。
- 数据库连接只从环境变量读取（仓库与证据不含口令）：`GSP_DB_NAME`、`GSP_DB_USER`、`GSP_DB_PASSWORD`（或 `PGPASSWORD`）、`GSP_DB_HOST`、`GSP_DB_PORT`。
- 可注入时钟：`GSP_NOW`（ISO8601，带时区）。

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

匿名可访问性复核（main `d4ca2ffe4c9a410517cc510355e6b6ca90d8a57d` 时点）：无 token 的 `git ls-remote` 显示 6 个分支 SHA 与本地一致；全新匿名 clone 内逐分支重跑 verifier，结果与上表一致；clone 内 `MANIFEST.sha256` 64 项 `bad=0`；`raw.githubusercontent.com` 与 codeload tarball 均 HTTP 200。详见 `evidence/remote-verification.txt`。该复核之后 main 仅追加本节证据与自查措辞更新，最终 main commit 见平台订单回复。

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
