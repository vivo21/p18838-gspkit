# wheelhouse（CPython 3.13 x86_64 离线依赖）

本目录是 gspkit 的离线 Python 依赖包集合，对应中标投标 AC2 的 `pip install 离线 wheelhouse` 承诺。

- 适用平台：CPython 3.13.x、x86_64，Windows（`win_amd64`）与 Linux（`manylinux2014_x86_64` / `manylinux_2_17_x86_64`，glibc >= 2.17）。纯 Python wheel 与平台无关；平台相关的只有 `psycopg-binary`，两种平台各一份。
- 版本清单：`requirements.lock.txt`（13 个发行包，固定版本）。
- 校验值：`SHA256SUMS`（14 个 wheel + `requirements.lock.txt` + 本 `README.md` 的 SHA-256）。
- 离线安装步骤、实测证据与范围边界：仓库根目录 `OFFLINE-INSTALL.md`。
- 不包含：PostgreSQL 17.6 服务端（外部前置）、PostgreSQL 客户端、可选的 Playwright（32 例 verifier 与工程均不导入）。
