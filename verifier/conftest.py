"""gspkit verifier 的 pytest 配置。

候选工程目录通过环境变量 CANDIDATE_ROOT 指定（默认 ../workspace）。
"""
import json
import os
import sys
from pathlib import Path

import pytest

VERIFIER_DIR = Path(__file__).resolve().parent
if str(VERIFIER_DIR) not in sys.path:
    sys.path.insert(0, str(VERIFIER_DIR))

CANDIDATE_ROOT = os.environ.get("CANDIDATE_ROOT") or str(
    VERIFIER_DIR.parent / "workspace"
)
CANDIDATE_ROOT = str(Path(CANDIDATE_ROOT).resolve())
if CANDIDATE_ROOT not in sys.path:
    sys.path.insert(0, CANDIDATE_ROOT)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402

from helpers import BASE_NOW, iso  # noqa: E402


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    """所有用例默认使用 BASE_NOW（2026-03-01 UTC）作为 gsp.clock.now()。"""
    monkeypatch.setenv("GSP_NOW", iso(BASE_NOW))
    return BASE_NOW


@pytest.fixture
def set_now(monkeypatch):
    def _set(value):
        if isinstance(value, str):
            raw = value
        else:
            raw = value.isoformat()
        monkeypatch.setenv("GSP_NOW", raw)

    return _set


@pytest.fixture
def make_user(db):
    counter = {"n": 0}

    def _make(role="purchaser", name=None):
        from gsp.models import User

        counter["n"] += 1
        return User.objects.create(
            name=name or f"验证人员{counter['n']:02d}", role=role
        )

    return _make


@pytest.fixture
def purchaser(make_user):
    return make_user(role="purchaser", name="验证采购员甲")


@pytest.fixture
def other_purchaser(make_user):
    return make_user(role="purchaser", name="验证采购员乙")


@pytest.fixture
def quality(make_user):
    return make_user(role="quality", name="验证质量负责人丙")


@pytest.fixture
def admin(make_user):
    return make_user(role="admin", name="验证管理员丁")


@pytest.fixture
def api_post():
    def _post(path, payload, user_id):
        client = Client()
        headers = {"HTTP_X_USER_ID": str(user_id)} if user_id is not None else {}
        response = client.post(
            path,
            data=json.dumps(payload, ensure_ascii=False),
            content_type="application/json",
            **headers,
        )
        try:
            body = response.json()
        except Exception:
            body = None
        return response.status_code, body

    return _post


@pytest.fixture
def api_get():
    def _get(path, user_id=None, params=None):
        client = Client()
        headers = {"HTTP_X_USER_ID": str(user_id)} if user_id is not None else {}
        response = client.get(path, params or {}, **headers)
        try:
            body = response.json()
        except Exception:
            body = None
        return response.status_code, body

    return _get
