"""冻结与拦截 5 例：过期冻结供应商/品种、冻结拦截、续期审核解冻与恢复。"""
from helpers import (
    initiate_first_deal,
    make_certificate,
    make_product,
    setup_approved_product,
    setup_approved_supplier,
)


def _scan(api_post, user_id):
    status, body = api_post("/api/expiry/scan/", {}, user_id)
    assert status == 200, (status, body)
    return body


def test_expired_certificate_freezes_supplier_and_products(api_post, api_get, purchaser, quality, set_now):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商冻甲", license_no="SYN-FZ-0001",
        certificate_no="SYN-CERT-FZ-0001", expires_at="2026-06-30",
    )
    product = setup_approved_product(
        api_post, purchaser.id, quality.id, supplier["id"], name="合成品种冻甲", approval_no="SYN-FZ-AP-0001",
        certificate_no="SYN-CERT-FZ-0002", expires_at="2027-03-01",
    )
    set_now("2026-06-30T00:00:00+00:00")
    _scan(api_post, quality.id)
    s0, d0 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert s0 == 200 and d0["frozen"] is False

    set_now("2026-07-01T00:00:00+00:00")
    _scan(api_post, quality.id)
    s1, d1 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert s1 == 200 and d1["frozen"] is True, d1
    s2, d2 = api_get(f"/api/products/{product['id']}/", purchaser.id)
    assert s2 == 200 and d2["frozen"] is True, d2
    s3, alerts = api_get(
        "/api/alerts/", quality.id,
        params={"owner_type": "supplier", "owner_id": supplier["id"], "level": "expired"},
    )
    assert s3 == 200
    assert any(a["expires_at"] == "2026-06-30" for a in alerts["items"])

    status, body = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 3, "unit_price": 100},
        purchaser.id,
    )
    assert status == 409, (status, body)
    assert "error" in body


def test_frozen_supplier_blocks_purchase_order(api_post, api_get, purchaser, quality, set_now):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商冻乙", license_no="SYN-FZ-0002",
        certificate_no="SYN-CERT-FZ-0003", expires_at="2026-04-01",
    )
    product = setup_approved_product(
        api_post, purchaser.id, quality.id, supplier["id"], name="合成品种冻乙", approval_no="SYN-FZ-AP-0002",
        certificate_no="SYN-CERT-FZ-0004", expires_at="2027-03-01",
    )
    set_now("2026-04-02T00:00:00+00:00")
    _scan(api_post, quality.id)
    s1, d1 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert d1["frozen"] is True
    status, body = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 3, "unit_price": 100},
        purchaser.id,
    )
    assert status == 409, (status, body)
    assert body and "error" in body


def test_frozen_product_blocks_inbound(api_post, api_get, purchaser, quality, set_now):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商冻丙", license_no="SYN-FZ-0003",
        certificate_no="SYN-CERT-FZ-0005", expires_at="2027-03-01",
    )
    product = setup_approved_product(
        api_post, purchaser.id, quality.id, supplier["id"], name="合成品种冻丙", approval_no="SYN-FZ-AP-0003",
        certificate_no="SYN-CERT-FZ-0006", expires_at="2026-04-01",
    )
    set_now("2026-04-02T00:00:00+00:00")
    _scan(api_post, quality.id)
    s1, d1 = api_get(f"/api/products/{product['id']}/", purchaser.id)
    assert d1["frozen"] is True
    s2, d2 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert d2["frozen"] is False
    status, body = api_post(
        "/api/inbounds/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 4},
        purchaser.id,
    )
    assert status == 409, (status, body)
    assert body and "error" in body


def test_unfreeze_requires_renewal_approval(api_post, api_get, purchaser, quality, set_now):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商冻丁", license_no="SYN-FZ-0004",
        certificate_no="SYN-CERT-FZ-0007", expires_at="2026-04-01",
    )
    product = setup_approved_product(
        api_post, purchaser.id, quality.id, supplier["id"], name="合成品种冻丁", approval_no="SYN-FZ-AP-0004",
        certificate_no="SYN-CERT-FZ-0008", expires_at="2027-03-01",
    )
    set_now("2026-04-02T00:00:00+00:00")
    _scan(api_post, quality.id)
    s1, d1 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert d1["frozen"] is True

    make_certificate(
        api_post, purchaser.id, "supplier", supplier["id"], cert_type="药品经营许可证",
        certificate_no="SYN-CERT-FZ-0007-RENEW", issued_at="2026-04-02", expires_at="2027-04-02",
    )
    _scan(api_post, quality.id)
    s2, d2 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert s2 == 200 and d2["frozen"] is True, d2

    s3, app = initiate_first_deal(api_post, purchaser.id, "supplier", supplier["id"], note="证照续期复核")
    assert s3 == 201, (s3, app)
    s4, d4 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert d4["frozen"] is True
    s5, body5 = api_post(f"/api/first-deals/{app['id']}/approve/", {}, quality.id)
    assert s5 == 200, (s5, body5)
    s6, d6 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert d6["frozen"] is False
    s7, d7 = api_get(f"/api/products/{product['id']}/", purchaser.id)
    assert d7["frozen"] is False

    set_now("2026-03-01T00:00:00+00:00")
    supplier2 = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商冻戊", license_no="SYN-FZ-0005",
        certificate_no="SYN-CERT-FZ-0009", expires_at="2026-04-01",
    )
    set_now("2026-04-02T00:00:00+00:00")
    _scan(api_post, quality.id)
    make_certificate(
        api_post, purchaser.id, "supplier", supplier2["id"], cert_type="药品经营许可证",
        certificate_no="SYN-CERT-FZ-0009-BAD", issued_at="2025-04-02", expires_at="2026-04-01",
    )
    s8, app2 = initiate_first_deal(api_post, purchaser.id, "supplier", supplier2["id"])
    assert s8 == 201, (s8, app2)
    s9, body9 = api_post(f"/api/first-deals/{app2['id']}/approve/", {}, quality.id)
    assert s9 == 409, (s9, body9)
    s10, d10 = api_get(f"/api/suppliers/{supplier2['id']}/", purchaser.id)
    assert d10["frozen"] is True


def test_unfreeze_restores_purchase_and_inbound(api_post, api_get, purchaser, quality, set_now):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商冻己", license_no="SYN-FZ-0006",
        certificate_no="SYN-CERT-FZ-0010", expires_at="2026-04-01",
    )
    product = setup_approved_product(
        api_post, purchaser.id, quality.id, supplier["id"], name="合成品种冻己", approval_no="SYN-FZ-AP-0006",
        certificate_no="SYN-CERT-FZ-0011", expires_at="2027-03-01",
    )
    set_now("2026-04-02T00:00:00+00:00")
    _scan(api_post, quality.id)
    s0, d0 = api_get(f"/api/products/{product['id']}/", purchaser.id)
    assert d0["frozen"] is True
    make_certificate(
        api_post, purchaser.id, "supplier", supplier["id"], cert_type="药品经营许可证",
        certificate_no="SYN-CERT-FZ-0010-RENEW", issued_at="2026-04-02", expires_at="2027-04-02",
    )
    s1, app = initiate_first_deal(api_post, purchaser.id, "supplier", supplier["id"])
    assert s1 == 201
    s2, body2 = api_post(f"/api/first-deals/{app['id']}/approve/", {}, quality.id)
    assert s2 == 200, (s2, body2)
    s3, d3 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    s4, d4 = api_get(f"/api/products/{product['id']}/", purchaser.id)
    assert d3["frozen"] is False and d4["frozen"] is False
    s5, order = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 6, "unit_price": 200},
        purchaser.id,
    )
    assert s5 == 201, (s5, order)
    s6, inbound = api_post(
        "/api/inbounds/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 6},
        purchaser.id,
    )
    assert s6 == 201, (s6, inbound)
