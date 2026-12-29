"""gspkit v1 自带测试：仅覆盖现行能力（建档、证照、到期计算、列表筛选）。"""
import json
from datetime import date

import pytest
from django.test import Client

from gsp.models import Certificate, Product, Supplier, User


def api(method, path, payload=None, user_id=None, **extra):
    client = Client()
    headers = {"HTTP_X_USER_ID": str(user_id)} if user_id else {}
    headers.update(extra)
    if method == "POST":
        return client.post(
            path,
            data=json.dumps(payload, ensure_ascii=False),
            content_type="application/json",
            **headers,
        )
    return client.get(path, **headers)


@pytest.fixture
def user(db):
    return User.objects.create(name="采购员甲", role="purchaser")


@pytest.fixture
def supplier(db, user):
    return Supplier.objects.create(name="安和医药有限公司", license_no="SYN-0001")


def test_supplier_create_via_api(db, user):
    r = api("POST", "/api/suppliers/", {"name": "明远医药有限公司", "license_no": "SYN-0002"}, user.id)
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "明远医药有限公司" and body["license_no"] == "SYN-0002"
    assert body["status"] == "active"


def test_supplier_create_missing_name_returns_422(db, user):
    r = api("POST", "/api/suppliers/", {"license_no": "SYN-0003"}, user.id)
    assert r.status_code == 422
    assert r.json()["error"] == "VALIDATION"


def test_product_create_and_list(db, user, supplier):
    r = api("POST", "/api/products/", {"supplier_id": supplier.id, "name": "合成片剂", "approval_no": "SYN-AP-1"}, user.id)
    assert r.status_code == 201
    r2 = api("GET", f"/api/products/?supplier_id={supplier.id}", user_id=user.id)
    assert r2.status_code == 200
    assert [p["name"] for p in r2.json()["items"]] == ["合成片剂"]


def test_certificate_expiry_date_calculation(db, user, supplier, monkeypatch):
    monkeypatch.setenv("GSP_NOW", "2026-01-15T00:00:00+00:00")
    r = api(
        "POST",
        "/api/certificates/",
        {
            "owner_type": "supplier",
            "owner_id": supplier.id,
            "cert_type": "药品经营许可证",
            "certificate_no": "SYN-CERT-1",
            "issued_at": "2026-01-01",
            "valid_months": 12,
        },
        user.id,
    )
    assert r.status_code == 201
    assert r.json()["expires_at"] == "2026-12-31"
    assert r.json()["days_remaining"] == 350


def test_certificate_requires_owner(db, user):
    r = api(
        "POST",
        "/api/certificates/",
        {
            "owner_type": "supplier",
            "owner_id": 999999,
            "cert_type": "营业执照",
            "certificate_no": "SYN-CERT-2",
            "issued_at": "2026-01-01",
            "expires_at": "2026-12-31",
        },
        user.id,
    )
    assert r.status_code == 404


def test_certificate_list_filter(db, user, supplier, monkeypatch):
    monkeypatch.setenv("GSP_NOW", "2026-01-15T00:00:00+00:00")
    Certificate.objects.create(
        owner_type="supplier",
        owner_id=supplier.id,
        cert_type="营业执照",
        certificate_no="SYN-CERT-3",
        issued_at=date(2026, 1, 1),
        expires_at=date(2026, 12, 31),
    )
    r = api("GET", f"/api/certificates/?owner_type=supplier&owner_id={supplier.id}", user_id=user.id)
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == 1 and items[0]["certificate_no"] == "SYN-CERT-3"


def test_supplier_list_filter_by_status_and_q(db, user, supplier):
    Supplier.objects.create(name="其他医药有限公司", license_no="SYN-0009", status="inactive")
    r = api("GET", "/api/suppliers/?q=安和", user_id=user.id)
    assert r.status_code == 200
    assert [s["name"] for s in r.json()["items"]] == ["安和医药有限公司"]
    r2 = api("GET", "/api/suppliers/?status=inactive", user_id=user.id)
    assert [s["name"] for s in r2.json()["items"]] == ["其他医药有限公司"]


def test_unknown_user_is_unauthorized(db):
    r = api("GET", "/api/suppliers/", user_id=999999)
    assert r.status_code == 401


def test_health_ok(db):
    r = api("GET", "/api/health")
    assert r.status_code == 200 and r.json()["ok"] is True
