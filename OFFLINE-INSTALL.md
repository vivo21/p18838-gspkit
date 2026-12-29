# gspkit 离线 wheelhouse：适用平台、版本清单、校验值与断网安装步骤

> 对应中标投标 bid 179076 的 AC2：“pip install 离线 wheelhouse，python manage.py migrate 与 seed_gsp，runserver 0.0.0.0:8225；Python 3.13、PostgreSQL 17.6（5433）”。本文件与 `wheelhouse/` 是对该承诺的补充交付（订单消息 #6219）。

## 1. 交付范围

- `wheelhouse/` 提供完成迁移、seed、启动与 32 例 verifier 所需的**全部 Python 依赖 wheel**，均从 PyPI 直接下载、未改动；固定版本写在 `wheelhouse/requirements.lock.txt`。
- 适用解释器：**CPython 3.13.x（x86_64）**。平台相关的只有 `psycopg-binary`，包内同时提供 Windows 与 Linux 两种 wheel；其余为纯 Python wheel。
- 不包含、也不以 wheelhouse 替代的外部前置：
  - **PostgreSQL 17.6 服务端**（本包实测 127.0.0.1:5433；数据库安装与启动属于环境前置，不在 pip wheel 范围内）；
  - **Playwright**：投标标为“可选”，初始工程、参考解、第二实现、三个规避实现与 32 例 verifier 均不导入 Playwright，因此未纳入 wheelhouse；
  - pip 本身：标准 CPython 3.13 安装自带 pip/venv（本轮实测 pip 26.3.1），wheelhouse 不重复打包 pip。

## 2. 适用平台

| 平台 | 状态 | 说明 |
|---|---|---|
| Windows x86_64（`win_amd64`） | **实测通过** | CPython **3.13.18**、pip 26.3.1、Windows 10 x64（NT 10.0.26300.0）；用 `wheelhouse/` 断网安装后跑六分支 verifier、空库 migrate/check/seed、runserver `/api/health`（见 §6 与 `evidence/py313-*`、`evidence/wheelhouse-*`）。 |
| Linux x86_64（glibc ≥ 2.17，`manylinux2014_x86_64` / `manylinux_2_17_x86_64`） | wheel 已提供，目标平台解析已验证；未在 Linux 实跑 | `psycopg_binary-3.3.11-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` 随包提供；用 pip 的 `--platform manylinux2014_x86_64 --python-version 313 --implementation cp --abi cp313 --dry-run` 解析到该 Linux wheel（`evidence/wheelhouse-linux-resolution.txt`）。其余为纯 Python wheel。 |
| macOS、ARM、PyPy、Python 3.10/3.11/3.12 | 不适用 | 未提供对应平台 wheel；本包 AC2 承诺的环境是 CPython 3.13 x86_64。 |

## 3. 版本清单（13 个发行包）

| 包 | 固定版本 | wheel 文件 | 平台 | 许可证 |
|---|---|---|---|---|
| Django | 5.1.15 | `django-5.1.15-py3-none-any.whl` | 纯 Python | BSD-3-Clause |
| asgiref | 3.14.0 | `asgiref-3.14.0-py3-none-any.whl` | 纯 Python | BSD-3-Clause |
| sqlparse | 0.6.1 | `sqlparse-0.6.1-py3-none-any.whl` | 纯 Python | BSD |
| psycopg | 3.3.11 | `psycopg-3.3.11-py3-none-any.whl` | 纯 Python | LGPL-3.0-only |
| psycopg-binary | 3.3.11 | `psycopg_binary-3.3.11-cp313-cp313-win_amd64.whl` | Windows x86_64 | LGPL-3.0-only |
| psycopg-binary | 3.3.11 | `psycopg_binary-3.3.11-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | Linux x86_64（glibc ≥ 2.17） | LGPL-3.0-only |
| pytest | 8.4.2 | `pytest-8.4.2-py3-none-any.whl` | 纯 Python | MIT |
| pytest-django | 4.11.1 | `pytest_django-4.11.1-py3-none-any.whl` | 纯 Python | BSD-3-Clause |
| iniconfig | 2.3.1 | `iniconfig-2.3.1-py3-none-any.whl` | 纯 Python | MIT |
| packaging | 26.4 | `packaging-26.4-py3-none-any.whl` | 纯 Python | Apache-2.0 OR BSD-2-Clause |
| pluggy | 1.7.0 | `pluggy-1.7.0-py3-none-any.whl` | 纯 Python | MIT |
| pygments | 2.21.1 | `pygments-2.21.1-py3-none-any.whl` | 纯 Python | BSD-2-Clause |
| colorama | 0.4.6 | `colorama-0.4.6-py2.py3-none-any.whl` | 纯 Python（仅 Windows 安装） | BSD |
| tzdata | 2026.6 | `tzdata-2026.6-py2.py3-none-any.whl` | 纯 Python（仅 Windows 安装） | Apache-2.0 |

说明：`requirements.lock.txt` 用环境标记让 `colorama`、`tzdata` 只在 Windows 安装；Linux 上它们可不装。`psycopg-binary` 的两个平台 wheel 在同一目录，pip 会按当前平台自动选择。所有 wheel 的 `Requires-Python` 与 CPython 3.13 兼容；纯 Python wheel 与平台无关。

## 4. 校验值

`wheelhouse/SHA256SUMS` 是 `sha256sum` 格式的完整清单，共 16 项（14 个 wheel + `requirements.lock.txt` + `wheelhouse/README.md`），本轮校验结果：**checked=16 bad=0**（`evidence/wheelhouse-checksums.txt`）。内容如下：

| 文件 | SHA-256 |
|---|---|
| `wheelhouse/README.md` | `e63738aedee0fcc078db1c9b09a2e26c3d26e2ac4a4733affac2a0ea226b73b7` |
| `wheelhouse/asgiref-3.14.0-py3-none-any.whl` | `45b323f140cf35211151344b25541a7221a54ac103353dff0eb9ef3a70817bf9` |
| `wheelhouse/colorama-0.4.6-py2.py3-none-any.whl` | `4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6` |
| `wheelhouse/django-5.1.15-py3-none-any.whl` | `117871e58d6eda37f09870b7d73a3d66567b03aecd515b386b1751177c413432` |
| `wheelhouse/iniconfig-2.3.1-py3-none-any.whl` | `9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7` |
| `wheelhouse/packaging-26.4-py3-none-any.whl` | `81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2` |
| `wheelhouse/pluggy-1.7.0-py3-none-any.whl` | `7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec` |
| `wheelhouse/psycopg-3.3.11-py3-none-any.whl` | `df7bcaeacddfe33dd05bf8d83b1ea575af3a1f79346f6a675f5f78d32eccc94e` |
| `wheelhouse/psycopg_binary-3.3.11-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | `d641d30966b584e9569cb9b05caa15d00d5555e976adef2235e6cbd3f4b573ee` |
| `wheelhouse/psycopg_binary-3.3.11-cp313-cp313-win_amd64.whl` | `011b6388694bc9ce869f086eeebe40a961a5f3c76d8aba04f8c9aabda19ae79a` |
| `wheelhouse/pygments-2.21.1-py3-none-any.whl` | `25abec17e464ad42ce80606a0f2f9d9097c59868e168ec41f28620c1d74f15e6` |
| `wheelhouse/pytest-8.4.2-py3-none-any.whl` | `872f880de3fc3a5bdc88a11b39c9710c3497a547cfa9320bc3c5e62fbf272e79` |
| `wheelhouse/pytest_django-4.11.1-py3-none-any.whl` | `1b63773f648aa3d8541000c26929c1ea63934be1cfa674c76436966d73fe6a10` |
| `wheelhouse/requirements.lock.txt` | `81e34d7b41fbe07e33b54619dbf0616de497cf0538cf12e853cbc982cce2af43` |
| `wheelhouse/sqlparse-0.6.1-py3-none-any.whl` | `3be5a72d04c873d690d7c6dedd33d6fae2ef82759881ceec02fc2efd0cba564f` |
| `wheelhouse/tzdata-2026.6-py2.py3-none-any.whl` | `0a10eec6e13ef16b627fabed9a5f2ba61a62b1c67f327305f4e7e412a70b4aec` |

校验方法（任选其一，均在仓库根目录执行）：

```bash
# Linux / Git Bash / WSL
cd wheelhouse && sha256sum -c SHA256SUMS && cd ..
```

```powershell
# Windows PowerShell（逐个文件核对 SHA256SUMS）
cd wheelhouse
Get-Content SHA256SUMS | ForEach-Object {
  $h, $name = $_ -split '  ', 2
  $actual = (Get-FileHash -Algorithm SHA256 $name).Hash.ToLower()
  if ($actual -ne $h) { throw "BAD $name" }
  Write-Output "OK $name"
}
cd ..
```

```bash
# 使用任意 Python 3（不依赖 pip）
python -c "import hashlib,pathlib; wh=pathlib.Path('wheelhouse'); rows=[l.split('  ',1) for l in (wh/'SHA256SUMS').read_text(encoding='utf-8').splitlines() if l.strip()]; bad=[n for h,n in rows if hashlib.sha256((wh/n).read_bytes()).hexdigest()!=h]; print('checked=%d bad=%d'%(len(rows),len(bad))); raise SystemExit(1 if bad else 0)"
```

仓库另有全仓 `MANIFEST.sha256`（含本文件、wheelhouse 与全部文档/代码/证据），在仓库根目录执行 `sha256sum -c MANIFEST.sha256`。

## 5. 断网安装步骤

前置：目标机器已安装 **CPython 3.13 x86_64**（自带 pip/venv）与 **PostgreSQL 17.6** 服务端；仓库已克隆或拷贝到目标机器（包含 `wheelhouse/`，`wheelhouse/` 在 `main` 分支）。

### 5.1 Linux x86_64（glibc ≥ 2.17）

```bash
git clone https://github.com/vivo21/p18838-gspkit
cd p18838-gspkit
python3.13 -m venv .venv313
. .venv313/bin/activate

# 1) 先校验 wheelhouse（16 项）
(cd wheelhouse && sha256sum -c SHA256SUMS)

# 2) 断网安装：只读本地 wheelhouse，不访问任何索引
python -m pip install --no-index --find-links wheelhouse --only-binary=:all: --no-cache-dir -r wheelhouse/requirements.lock.txt

# 3) 核对实际版本
python -c "import sys,django,psycopg,pytest,pytest_django; print(sys.version.split()[0], django.get_version(), psycopg.__version__, pytest.__version__, pytest_django.__version__)"
# 预期：3.13.x 5.1.15 3.3.11 8.4.2 4.11.1
```

### 5.2 Windows x86_64（`win_amd64`）

```powershell
git clone https://github.com/vivo21/p18838-gspkit
cd p18838-gspkit
py -3.13 -m venv .venv313

# 1) 校验 wheelhouse（16 项）
cd wheelhouse
Get-Content SHA256SUMS | ForEach-Object {
  $h, $name = $_ -split '  ', 2
  $actual = (Get-FileHash -Algorithm SHA256 $name).Hash.ToLower()
  if ($actual -ne $h) { throw "BAD $name" }
  Write-Output "OK $name"
}
cd ..

# 2) 断网安装
.venv313\Scripts\python.exe -m pip install --no-index --find-links wheelhouse --only-binary=:all: --no-cache-dir -r wheelhouse\requirements.lock.txt

# 3) 核对实际版本
.venv313\Scripts\python.exe -c "import sys,django,psycopg,pytest,pytest_django; print(sys.version.split()[0], django.get_version(), psycopg.__version__, pytest.__version__, pytest_django.__version__)"
# 预期：3.13.x 5.1.15 3.3.11 8.4.2 4.11.1
```

`--no-index` 与 `--find-links wheelhouse` 保证 pip 只解析本地 wheel；无需外网。本轮在 Windows + CPython 3.13.18 实测时把 `PIP_NO_INDEX=1`、`PIP_NO_CACHE_DIR=1` 一并设置，输出 `Successfully installed Django-5.1.15 asgiref-3.14.0 colorama-0.4.6 iniconfig-2.3.1 packaging-26.4 pluggy-1.7.0 psycopg-3.3.11 psycopg-binary-3.3.11 pygments-2.21.1 pytest-8.4.2 pytest-django-4.11.1 sqlparse-0.6.1 tzdata-2026.6`（`evidence/wheelhouse-install-py313.txt`）。

### 5.3 安装后的复验

安装依赖在 venv 中完成后，再切换实现分支跑验收器（`wheelhouse/` 只存在于 main，切分支后不会丢已安装的包）：

```bash
git checkout solution-ref
export GSP_DB_HOST=127.0.0.1 GSP_DB_PORT=5433 GSP_DB_USER=postgres
export GSP_DB_PASSWORD='<你的本地 PostgreSQL 口令>'
export GSP_VERIFY_DB_NAME=gspkit_verify
python verifier/run_verifier.py --candidate workspace
```

其它分支把 `solution-ref` 换成 `alt-ref`、`evade-1`、`evade-2`、`evade-3` 或 `main`（main 的 `workspace/` 是初始 v1）。

在 `workspace/` 下执行迁移、seed 与启动（以 `solution-ref` 为例）：

```bash
cd workspace
export GSP_DB_NAME=gspkit_local
python manage.py migrate
python manage.py check
python manage.py seed_gsp    # 首次：users=4 suppliers=60 products=300 certificates=800 approvals=500 purchase_orders=300 seed=20261227
python manage.py seed_gsp    # 再次运行：计数不变（幂等）
python manage.py runserver 0.0.0.0:8225
# 另开终端：curl http://127.0.0.1:8225/api/health -> {"ok": true, "now": "..."}
```

## 6. 本轮实测证据（CPython 3.13.18 + PostgreSQL 17.6）

环境：CPython **3.13.18**（uv 管理的 Windows x86_64 构建）、pip 26.3.1；Django 5.1.15、psycopg 3.3.11、pytest 8.4.2、pytest-django 4.11.1（全部由本地 wheelhouse 离线安装）；PostgreSQL **17.6**（127.0.0.1:5433）；Windows 10 x64 NT 10.0.26300.0。

| 检查 | 结果 | 证据 |
|---|---|---|
| wheelhouse 校验 | 16 项 checked，bad=0 | `evidence/wheelhouse-checksums.txt` |
| 断网安装（`--no-index --find-links wheelhouse`，`PIP_NO_INDEX=1`，`--no-cache-dir`） | 成功安装 13 个发行包；import 版本：Python 3.13.18 / Django 5.1.15 / psycopg 3.3.11 / pytest 8.4.2 / pytest-django 4.11.1 | `evidence/wheelhouse-install-py313.txt` |
| Linux 目标平台解析（pip dry-run `--platform manylinux2014_x86_64 --python-version 313 --abi cp313`） | 选择 `psycopg_binary-3.3.11-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl`，Would install 全部依赖 | `evidence/wheelhouse-linux-resolution.txt` |
| 六分支 verifier（3.13.18 离线环境） | `solution-ref` 32 passed；`alt-ref` 32 passed；`main` 4 passed/28 failed；`evade-1` 2 failed/30 passed；`evade-2` 2 failed/30 passed；`evade-3` 4 failed/28 passed | `evidence/py313-verifier-*.txt` |
| 空库 migrate/check/seed 两次（solution-ref，3.13.18） | 迁移 0001/0002/0003 OK；`check` 0 issues；seed 两次均 `users=4 suppliers=60 products=300 certificates=800 approvals=500 purchase_orders=300 seed=20261227` | `evidence/py313-fresh-db-solution-ref.txt` |
| runserver `0.0.0.0:8225` + `GET /api/health` | HTTP 200 `{"ok": true, "now": "2026-12-29T19:27:03.091257+00:00"}` | `evidence/py313-runserver-health.txt` |

结论：AC2 承诺的 CPython 3.13 + PostgreSQL 17.6 + 离线 wheelhouse 环境已在本轮真实建立并跑通（Windows x86_64 实测；Linux x86_64 提供 wheel 并完成目标平台解析，未在 Linux 实跑）。此前 3.10.11 的运行记录仍保留在 `EVIDENCE.md` 与 `evidence/` 中，未被改写。
