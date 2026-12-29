# 实测证据（EVIDENCE）

> 环境：Windows NT 10.0.26300.0；Python 3.10.11；Django 5.1.15；psycopg 3.3.11；pytest 9.2.0；pytest-django 4.11.1；PostgreSQL 17.6（127.0.0.1:5433）。数据库口令全部经环境变量传入，不出现在仓库与证据正文；公开证据里的命令均未包含口令。所有分支的 verifier 原始输出按 `<repo>`/`<task>` 脱敏了本机绝对路径，测试数字与失败名保持原样。

## 1. 最终分支、SHA 与 verifier 结果（两轮一致）

| 分支 | commit | verifier 结果 | 原始输出 |
|---|---|---|---|
| `main`（初始 v1 workspace） | `42b3c853b445bfc1f32f292638d42dd9d55995d9` | 4 passed, 28 failed | `evidence/verifier-initial-workspace.txt` |
| `solution-ref`（参考解） | `beb7d2c72796ee57ede7680deaf6df182d2f87b4` | **32 passed** | `evidence/verifier-solution-ref.txt` |
| `alt-ref`（第二正确实现） | `c3346419156e216f2b62aff11230a2d43d17f8e8` | **32 passed** | `evidence/verifier-alt-ref.txt` |
| `evade-1`（审批不校验证照有效期） | `5c9ada791d408e9cb7c133478eadbfbac2774431` | 2 failed, 30 passed | `evidence/verifier-evade-1.txt` |
| `evade-2`（采购单不落快照、实时关联档案） | `be47def8174efa7df099d02d95fc1081e40d3a84` | 2 failed, 30 passed | `evidence/verifier-evade-2.txt` |
| `evade-3`（发起变更即覆盖旧值） | `689b2ebb862c812f9c86d3556bad14952c03334c` | 4 failed, 28 passed | `evidence/verifier-evade-3.txt` |

复跑命令（对每个分支 checkout 后执行）：

```
python verifier/run_verifier.py --candidate workspace --pytest-args -rf --tb=line
```

两轮独立复跑结果见 `evidence/stability-rounds.txt`（每个分支两轮数字一致）；汇总见 `evidence/final-summary.txt`。

### 失败用例名

- `main` 初始基线：初始回归 4 例通过；其余 28 例失败（初始工程没有首营/冻结/预警/版本/快照/审计能力）。
- `evade-1`：`test_first_deal.py::test_quality_can_approve_valid_certificate`、`test_freeze.py::test_unfreeze_requires_renewal_approval` 失败（过期证照仍被批准）。
- `evade-2`：`test_purchase_audit.py::test_purchase_order_stores_archive_version_snapshot`、`test_purchase_audit.py::test_later_change_does_not_alter_historical_order_display` 失败。
- `evade-3`：`test_change_versions.py::test_key_field_change_creates_pending_request`、`test_change_versions.py::test_pending_change_keeps_old_value`、`test_change_versions.py::test_rejected_change_leaves_target_unchanged`、`test_purchase_audit.py::test_audit_records_before_after_and_actor` 失败。

## 2. 买方点名的四项断言：测试路径与依据

| 断言 | 测试文件::用例 | 断言内容（来自 `verifier/test_*.py`） |
|---|---|---|
| 未批禁止 | `verifier/test_first_deal.py::test_unapproved_supplier_blocks_purchase_order` | 未批准供应商 + 未批准品种时 `POST /api/purchase-orders/` → 409；供应商批准后仍 409；品种也批准后 → 201 |
| 未批禁止 | `verifier/test_first_deal.py::test_unapproved_product_blocks_inbound` | 供应商已批准、品种未批准时 `POST /api/inbounds/` → 409；品种批准后 → 201 |
| 过期冻结 | `verifier/test_freeze.py::test_expired_certificate_freezes_supplier_and_products` | 到期日当天扫描仍不冻结；次日扫描后供应商 `frozen=True`、其品种 `frozen=True`、生成 `expired` 预警、采购单 → 409 |
| 过期冻结 | `verifier/test_freeze.py::test_frozen_supplier_blocks_purchase_order` | 供应商证照过期次日扫描后 `frozen=True`，采购单 → 409 |
| 过期冻结 | `verifier/test_freeze.py::test_frozen_product_blocks_inbound` | 品种证照过期次日扫描后仅品种冻结（供应商未冻结），入库 → 409 |
| 续期解冻 | `verifier/test_freeze.py::test_unfreeze_requires_renewal_approval` | 冻结后上传同类型新证 → 仍冻结；发起续期复核未批准 → 仍冻结；质量负责人批准有效新证 → 解冻（含品种）；另：续期证照已过期时批准 → 409、保持冻结 |
| 续期解冻 | `verifier/test_freeze.py::test_unfreeze_restores_purchase_and_inbound` | 续期审核通过后供应商与品种均未冻结，采购单 → 201、入库单 → 201 |
| 旧值与快照还原 | `verifier/test_change_versions.py::test_pending_change_keeps_old_value` | 待审变更期间供应商名称仍为旧值、`version=1`，新建采购单快照仍为旧名称、`supplier_version=1` |
| 旧值与快照还原 | `verifier/test_change_versions.py::test_approved_change_uses_new_version_for_new_orders` | 批准后名称/证照号为新值、`version=2`，档案 v1 archived / v2 active；新采购单快照为新名称、`supplier_version=2` |
| 旧值与快照还原 | `verifier/test_change_versions.py::test_restore_archive_version_by_number` | 批准改名（v2）后按 v1 还原：目标回到 v1 数据、`version=3`、档案 `[1 archived, 2 archived, 3 active]` |
| 旧值与快照还原 | `verifier/test_purchase_audit.py::test_purchase_order_stores_archive_version_snapshot` | 采购单落快照（供应商/品种名称与版本、证照清单）；下单后换证并归档旧证，旧采购单仍展示下单时旧证清单，不含新证 |
| 旧值与快照还原 | `verifier/test_purchase_audit.py::test_later_change_does_not_alter_historical_order_display` | 下单后批准供应商改名：旧采购单快照仍为旧名称/旧版本；新采购单用新名称与 `supplier_version=2` |

配套覆盖：`test_change_versions.py::test_key_field_change_creates_pending_request`（发起待审）、`test_change_versions.py::test_rejected_change_leaves_target_unchanged`（驳回不变）、`test_change_versions.py::test_archived_certificate_is_queryable`（旧证归档可查）、`test_purchase_audit.py::test_audit_records_before_after_and_actor`（审计前后值+操作人）、`test_purchase_audit.py::test_audit_is_immutable`（数据库触发器拒绝 UPDATE/DELETE）。

## 3. 验收器文件清点（10 个文件、32 个用例）

`verifier/`：`pytest.ini`、`conftest.py`、`helpers.py`、`run_verifier.py`、`test_regression.py`（6）、`test_first_deal.py`（6）、`test_freeze.py`（5）、`test_expiry_alerts.py`（5）、`test_change_versions.py`（6）、`test_purchase_audit.py`（4）。合计 10 文件、32 用例。

用例计数依据：pytest 汇总行（`evidence/verifier-*.txt` 中 `32 passed`、`2 failed, 30 passed`、`4 failed, 28 passed`、`28 failed, 4 passed`）。

## 4. 初始工程自带测试

`python -m pytest -q gsp/tests/test_baseline.py`：`main` 9 passed；`solution-ref` 9 passed；`alt-ref` 9 passed。原始输出：`evidence/own-tests-*.txt`。

## 5. 全新数据库证据

每个分支使用丢弃后重建的空库（初始：`gspkit_init`；参考解：`gspkit_ref`；第二实现：`gspkit_alt`，均为本地测试库名），依次执行 `migrate`、`check`、`seed_gsp` 两次：

- `evidence/fresh-db-initial-workspace.txt`：应用 `gsp.0001_initial`；`seed_gsp` 两次均为 `users=4 suppliers=60 products=300 certificates=800 seed=20261227`；无审计表/触发器（初始版不含审计）。
- `evidence/fresh-db-solution-ref.txt` / `fresh-db-alt-ref.txt`：应用 `gsp.0001_initial`、`0002_certificate_replaced_by_certificate_status_and_more`、`0003_audit_immutable`；`check` 无问题；`seed_gsp` 两次均 `users=4 suppliers=60 products=300 certificates=800 approvals=500 purchase_orders=300 seed=20261227`；表含 `gsp_archiveversion, gsp_auditlog, gsp_certificate, gsp_changerequest, gsp_expiryalert, gsp_firstdeal, gsp_inboundorder, gsp_product, gsp_purchaseorder, gsp_supplier, gsp_user`；`gsp_auditlog` 上触发器：`gsp_auditlog_no_truncate`、`gsp_auditlog_no_update_delete`。

## 6. 补丁可应用性与分支一致性

`evidence/patches-apply.txt`：在 `main` 的干净 Git worktree 上，对 `solution/fix.patch`、`solution/alternative.patch`、`evasion/evade-1.patch`、`evasion/evade-2.patch`、`evasion/evade-3.patch` 逐一：

- `git apply --check` → exit 0
- `git apply` → exit 0
- `git add -A workspace && git diff --cached --quiet <branch> -- workspace` → exit 0（应用结果与对应分支逐字节一致）
- 应用后 workspace 内 `.py/.txt/.ini/.md` 文件含 CR 的数量均为 0

## 7. 两套正确实现的等价性

`evidence/compare-implementations.txt`：在各自全新库上跑同一 HTTP 场景（供应商建档+证照+首营批准 → 品种建档+证照+首营批准 → 供应商变更批准 → 按版本 1 还原 → 同类型证照换发 → 采购单），导出档案版本链与审计记录（忽略时间戳与自增时间）：

- `solution-ref`：4 条档案版本、13 条审计；`alt-ref`：4 条档案版本、13 条审计。
- 两个导出 JSON 的 SHA-256 相同：`3093bd02859ad0161427873904f436413126f02d4bba6554044f011210579f54`（`identical=True`）。
- 供应商档案版本链：`合成比对供应商@v1(archived) → 合成比对供应商-新版@v2(archived) → 合成比对供应商@v3(active)`；审计动作顺序：`supplier.create, certificate.create, first_deal.create, first_deal.approve, product.create, certificate.create, first_deal.create, first_deal.approve, change_request.create, change_request.approve, archive.restore, certificate.create, purchase_order.create`。

## 8. 依赖版本来源

`evidence/versions.txt`：由本机 `import sys, django, psycopg, pytest, pytest_django` 与 `psql` 的 `select version()` 实测得到：Python 3.10.11、Django 5.1.15、psycopg 3.3.11、pytest 9.2.0、pytest-django 4.11.1、PostgreSQL 17.6。

> 说明：中标投标写的是 Python 3.13 与 pytest 8；本机实际只有 Python 3.10.11 与 pytest 9.2.0，所有运行均在该实际环境完成，文档按实际记录（`README.md` 亦注明）。代码不使用 Python 3.11+ 专有语法。

## 9. 不可伪造项 / 待确认项

- 本证据全部由 AI 执行方在本机实际运行产生；未伪造任何真人签字或人工复核记录。
- AC3 的“verifier 由工程师独立设计复核”：本包已由执行方独立于实现设计 verifier，并用第二正确实现（32 passed）与三个规避实现（2/2/4 failed）交叉验证；本轮未取得真人工程师签字或平台独立审查报告，如需该记录请按工作台流程另行安排（详见 SELF-CHECK.md §5）。
- 若买方要求补 Python 3.13 / pytest 8 环境复跑或离线 wheelhouse，可在对应环境重跑上述命令；当前交付不声称已在 Python 3.13 上运行过。
