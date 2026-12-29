#!/usr/bin/env python
"""gspkit 验证器入口。

用法：
    python verifier/run_verifier.py --candidate workspace
    python verifier/run_verifier.py --candidate <某个分支的 workspace 目录>

数据库连接（环境变量，或预先在环境里给出）：
    GSP_DB_HOST / GSP_DB_PORT / GSP_DB_USER / GSP_DB_PASSWORD
    GSP_VERIFY_DB_NAME  可选，默认 gspkit_verify（pytest 会建 test_<name>）

退出码：0 = 全部通过；非 0 = 存在失败或错误。
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

VERIFIER_DIR = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Run the gspkit verifier")
    parser.add_argument(
        "--candidate",
        default=os.environ.get("CANDIDATE_ROOT", str(VERIFIER_DIR.parent / "workspace")),
        help="候选工程根目录（含 manage.py）",
    )
    parser.add_argument(
        "--pytest-args",
        nargs=argparse.REMAINDER,
        default=[],
        help="追加给 pytest 的参数（放在最后）",
    )
    args = parser.parse_args()

    candidate = Path(args.candidate).resolve()
    if not (candidate / "manage.py").exists():
        print(f"ERROR: {candidate} 下没有 manage.py", file=sys.stderr)
        return 2

    env = os.environ.copy()
    env["CANDIDATE_ROOT"] = str(candidate)
    env.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(candidate) + (os.pathsep + existing if existing else "")
    env["GSP_DB_NAME"] = env.get("GSP_VERIFY_DB_NAME", "gspkit_verify")

    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "--create-db",
        "-q",
        str(VERIFIER_DIR),
    ]
    if args.pytest_args:
        cmd.extend(args.pytest_args)

    print(f"candidate: {candidate}")
    print(f"test database base name: test_{env['GSP_DB_NAME']}")
    return subprocess.call(cmd, cwd=str(VERIFIER_DIR), env=env)


if __name__ == "__main__":
    sys.exit(main())
