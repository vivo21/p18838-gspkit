"""首营审批 6 例：未批禁止、发起、审核、岗位分离、驳回再提。"""
from helpers import (
    initiate_first_deal,
    make_certificate,
    make_product,
    make_supplier,
    setup_approved_product,
    setup_approved_supplier,
    setup_supplier_with_cert,
)


def test_unapproved_supplier_blocks_purchase_order(api_post, api_get, purchaser, quality):
    supplier = setup_supplier_with_cert(
        api_post, purchaser.id, quality.id, name="合成供应商甲", license_no="SYN-FD-0001",
        certificate_no="SYN-CERT-FD-0001",
    )
    product = make_product(api_post, purchaser.id, supplier["id"], name="合成品种甲", approval_no="SYN-FD-AP-0001")
    make_certificate(
        api_post, purchaser.id, "product", product["id"], cert_type="药品注册证",
        certificate_no="SYN-CERT-FD-0002",
    )
    status, body = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 10, "unit_price": 1250},
        purchaser.id,
    )
    assert status == 409, (status, body)
    assert "error" in body

    s1, app_s = initiate_first_deal(api_post, purchaser.id, "supplier", supplier["id"])
    assert s1 == 201
    s2, approved_s = api_post(f"/api/first-deals/{app_s['id']}/approve/", {}, quality.id)
    assert s2 == 200, (s2, approved_s)

    status_still, body_still = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 10, "unit_price": 1250},
        purchaser.id,
    )
    assert status_still == 409, (status_still, body_still)

    s3, app_p = initiate_first_deal(api_post, purchaser.id, "product", product["id"])
    assert s3 == 201
    s4, approved_p = api_post(f"/api/first-deals/{app_p['id']}/approve/", {}, quality.id)
    assert s4 == 200, (s4, approved_p)

    status_ok, order = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 10, "unit_price": 1250},
        purchaser.id,
    )
    assert status_ok == 201, (status_ok, order)


def test_unapproved_product_blocks_inbound(api_post, api_get, purchaser, quality):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商乙", license_no="SYN-FD-0002",
        certificate_no="SYN-CERT-FD-0003",
    )
    product = make_product(api_post, purchaser.id, supplier["id"], name="合成品种乙", approval_no="SYN-FD-AP-0002")
    make_certificate(
        api_post, purchaser.id, "product", product["id"], cert_type="药品注册证",
        certificate_no="SYN-CERT-FD-0004",
    )
    status, body = api_post(
        "/api/inbounds/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 8},
        purchaser.id,
    )
    assert status == 409, (status, body)
    assert "error" in body

    s1, app_p = initiate_first_deal(api_post, purchaser.id, "product", product["id"])
    assert s1 == 201
    s2, approved_p = api_post(f"/api/first-deals/{app_p['id']}/approve/", {}, quality.id)
    assert s2 == 200, (s2, approved_p)
    status_ok, inbound = api_post(
        "/api/inbounds/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 8},
        purchaser.id,
    )
    assert status_ok == 201, (status_ok, inbound)


def test_purchaser_can_initiate_first_deal(api_post, api_get, purchaser, quality):
    supplier = setup_supplier_with_cert(
        api_post, purchaser.id, quality.id, name="合成供应商丙", license_no="SYN-FD-0003",
        certificate_no="SYN-CERT-FD-0005",
    )
    status, app = api_post(
        "/api/first-deals/",
        {"target_type": "supplier", "target_id": supplier["id"], "note": "首次首营"},
        purchaser.id,
    )
    assert status == 201, (status, app)
    assert app["status"] == "pending"
    assert app["initiated_by"] == purchaser.id
    assert app["target_type"] == "supplier"
    assert app["target_id"] == supplier["id"]

    s2, listing = api_get(
        "/api/first-deals/", quality.id,
        params={"target_type": "supplier", "target_id": supplier["id"]},
    )
    assert s2 == 200
    assert any(item["id"] == app["id"] for item in listing["items"])
    s3, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert s3 == 200
    assert detail["first_deal_status"] == "pending"


def test_quality_can_approve_valid_certificate(api_post, api_get, purchaser, quality):
    supplier = setup_supplier_with_cert(
        api_post, purchaser.id, quality.id, name="合成供应商丁", license_no="SYN-FD-0004",
        certificate_no="SYN-CERT-FD-0006",
    )
    status, app = initiate_first_deal(api_post, purchaser.id, "supplier", supplier["id"])
    assert status == 201
    s2, body = api_post(f"/api/first-deals/{app['id']}/approve/", {}, quality.id)
    assert s2 == 200, (s2, body)
    assert body["status"] == "approved"
    assert body["decided_by"] == quality.id
    s3, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail["first_deal_status"] == "approved"
    assert detail["frozen"] is False

    expired_supplier = setup_supplier_with_cert(
        api_post, purchaser.id, quality.id, name="合成供应商戊", license_no="SYN-FD-0005",
        certificate_no="SYN-CERT-FD-0007", issued_at="2025-01-01", expires_at="2026-02-01",
    )
    s4, app2 = initiate_first_deal(api_post, purchaser.id, "supplier", expired_supplier["id"])
    assert s4 == 201
    s5, body2 = api_post(f"/api/first-deals/{app2['id']}/approve/", {}, quality.id)
    assert s5 == 409, (s5, body2)
    assert "error" in body2
    s6, detail2 = api_get(f"/api/suppliers/{expired_supplier['id']}/", purchaser.id)
    assert detail2["first_deal_status"] != "approved"


def test_purchaser_cannot_self_approve(api_post, api_get, purchaser, quality):
    supplier = setup_supplier_with_cert(
        api_post, purchaser.id, quality.id, name="合成供应商己", license_no="SYN-FD-0006",
        certificate_no="SYN-CERT-FD-0008",
    )
    status, app = initiate_first_deal(api_post, purchaser.id, "supplier", supplier["id"])
    assert status == 201
    s2, body2 = api_post(f"/api/first-deals/{app['id']}/approve/", {}, purchaser.id)
    assert s2 == 403, (s2, body2)
    assert "error" in body2
    s3, detail = api_get(f"/api/first-deals/", purchaser.id, params={"target_type": "supplier", "target_id": supplier["id"]})
    assert detail["items"][0]["status"] == "pending"

    supplier2 = setup_supplier_with_cert(
        api_post, purchaser.id, quality.id, name="合成供应商庚", license_no="SYN-FD-0007",
        certificate_no="SYN-CERT-FD-0009",
    )
    s4, app2 = initiate_first_deal(api_post, quality.id, "supplier", supplier2["id"])
    assert s4 == 201
    s5, body5 = api_post(f"/api/first-deals/{app2['id']}/approve/", {}, quality.id)
    assert s5 == 403, (s5, body5)
    assert "error" in body5


def test_rejected_application_can_be_modified_and_resubmitted(api_post, api_get, purchaser, quality):
    supplier = setup_supplier_with_cert(
        api_post, purchaser.id, quality.id, name="合成供应商辛", license_no="SYN-FD-0008",
        certificate_no="SYN-CERT-FD-0010",
    )
    status, app = initiate_first_deal(api_post, purchaser.id, "supplier", supplier["id"], note="首次提交")
    assert status == 201
    s2, body2 = api_post(
        f"/api/first-deals/{app['id']}/reject/",
        {"reason": "资料不全，请补充"},
        quality.id,
    )
    assert s2 == 200, (s2, body2)
    assert body2["status"] == "rejected"
    s3, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail["first_deal_status"] != "approved"

    s4, body4 = api_post(
        f"/api/first-deals/{app['id']}/resubmit/",
        {"note": "已补充合成资料"},
        purchaser.id,
    )
    assert s4 == 200, (s4, body4)
    assert body4["status"] == "pending"
    assert body4["note"] == "已补充合成资料"
    s5, body5 = api_post(f"/api/first-deals/{app['id']}/approve/", {}, quality.id)
    assert s5 == 200, (s5, body5)
    assert body5["status"] == "approved"
    s6, detail2 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail2["first_deal_status"] == "approved"
