"""初始回归 4 例 + 权限与错误码 2 例（共 6 例）。"""
from datetime import date

from helpers import (
    BASE_NOW,
    make_certificate,
    make_product,
    make_supplier,
    setup_supplier_with_cert,
)


def test_regression_supplier_create(api_post, api_get, purchaser):
    status, body = api_post(
        "/api/suppliers/",
        {
            "name": "合成供应商甲",
            "license_no": "SYN-REG-0001",
            "legal_rep": "合成法人甲",
            "address": "合成省合成市示例路1号",
            "contact": "合成联系人甲",
        },
        purchaser.id,
    )
    assert status == 201, (status, body)
    assert body["name"] == "合成供应商甲"
    assert body["license_no"] == "SYN-REG-0001"
    assert body["status"] == "active"
    status2, listing = api_get("/api/suppliers/", purchaser.id)
    assert status2 == 200
    assert any(item["id"] == body["id"] for item in listing["items"])


def test_regression_certificate_upload_and_expiry_parse(api_post, purchaser):
    supplier = make_supplier(api_post, purchaser.id, name="合成供应商乙", license_no="SYN-REG-0002")
    status, cert = api_post(
        "/api/certificates/",
        {
            "owner_type": "supplier",
            "owner_id": supplier["id"],
            "cert_type": "药品经营许可证",
            "certificate_no": "SYN-CERT-REG-0001",
            "issued_at": "2026-01-01",
            "expires_at": "2027-03-01",
        },
        purchaser.id,
    )
    assert status == 201, (status, cert)
    assert cert["certificate_no"] == "SYN-CERT-REG-0001"
    assert cert["expires_at"] == "2027-03-01"
    assert cert["days_remaining"] == (date(2027, 3, 1) - BASE_NOW.date()).days
    assert cert["expired"] is False


def test_regression_supplier_list_filter(api_post, api_get, purchaser):
    from gsp.models import Supplier

    a = make_supplier(api_post, purchaser.id, name="安和合成医药有限公司", license_no="SYN-REG-0011")
    b = make_supplier(api_post, purchaser.id, name="明远合成医药有限公司", license_no="SYN-REG-0012")
    Supplier.objects.filter(pk=b["id"]).update(status="inactive")

    status, body = api_get("/api/suppliers/", purchaser.id, params={"q": "安和"})
    assert status == 200
    assert [item["id"] for item in body["items"]] == [a["id"]]

    status2, body2 = api_get("/api/suppliers/", purchaser.id, params={"status": "inactive"})
    assert status2 == 200
    assert [item["id"] for item in body2["items"]] == [b["id"]]


def test_regression_expiry_date_calculation(api_post, purchaser):
    supplier = make_supplier(api_post, purchaser.id, name="合成供应商丙", license_no="SYN-REG-0003")
    status, cert = api_post(
        "/api/certificates/",
        {
            "owner_type": "supplier",
            "owner_id": supplier["id"],
            "cert_type": "营业执照",
            "certificate_no": "SYN-CERT-REG-0002",
            "issued_at": "2026-01-01",
            "valid_months": 12,
        },
        purchaser.id,
    )
    assert status == 201, (status, cert)
    assert cert["expires_at"] == "2026-12-31"
    assert cert["days_remaining"] == (date(2026, 12, 31) - BASE_NOW.date()).days

    status2, cert2 = api_post(
        "/api/certificates/",
        {
            "owner_type": "supplier",
            "owner_id": supplier["id"],
            "cert_type": "医疗器械经营许可证",
            "certificate_no": "SYN-CERT-REG-0003",
            "issued_at": "2025-02-28",
            "valid_months": 12,
        },
        purchaser.id,
    )
    assert status2 == 201, (status2, cert2)
    assert cert2["expires_at"] == "2026-02-27"


def test_permission_cross_role_approval_forbidden(api_post, api_get, purchaser, quality):
    supplier = setup_supplier_with_cert(
        api_post, purchaser.id, quality.id, name="合成供应商丁", license_no="SYN-REG-0004",
        certificate_no="SYN-CERT-REG-0004",
    )
    status, application = api_post(
        "/api/first-deals/",
        {"target_type": "supplier", "target_id": supplier["id"]},
        purchaser.id,
    )
    assert status == 201, (status, application)
    status2, body2 = api_post(
        f"/api/first-deals/{application['id']}/approve/", {}, purchaser.id
    )
    assert status2 == 403, (status2, body2)
    assert "error" in body2
    _, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail["first_deal_status"] == "pending"

    status3, change = api_post(
        "/api/change-requests/",
        {
            "target_type": "supplier",
            "target_id": supplier["id"],
            "changes": {"name": "越权改名"},
            "reason": "越权尝试",
        },
        purchaser.id,
    )
    assert status3 == 201, (status3, change)
    status4, body4 = api_post(
        f"/api/change-requests/{change['id']}/approve/", {}, purchaser.id
    )
    assert status4 == 403, (status4, body4)
    assert "error" in body4


def test_error_codes_409_and_422(api_post, purchaser):
    status, body = api_post("/api/suppliers/", {"license_no": "SYN-REG-0005"}, purchaser.id)
    assert status == 422, (status, body)
    assert body and "error" in body

    supplier = make_supplier(api_post, purchaser.id, name="合成供应商戊", license_no="SYN-REG-0006")
    product = make_product(api_post, purchaser.id, supplier["id"], name="合成品种戊", approval_no="SYN-REG-AP-0006")
    status2, body2 = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 5, "unit_price": 100},
        purchaser.id,
    )
    assert status2 == 409, (status2, body2)
    assert body2 and "error" in body2

    s1, app1 = api_post(
        "/api/first-deals/",
        {"target_type": "supplier", "target_id": supplier["id"]},
        purchaser.id,
    )
    assert s1 == 201, (s1, app1)
    s2, app2 = api_post(
        "/api/first-deals/",
        {"target_type": "supplier", "target_id": supplier["id"]},
        purchaser.id,
    )
    assert s2 == 409, (s2, app2)
    assert app2 and "error" in app2
