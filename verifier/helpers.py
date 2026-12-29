"""verifier 公共数据与契约级建数据辅助（只走公开 HTTP API）。"""
from datetime import datetime, timezone

BASE_NOW = datetime(2026, 3, 1, 0, 0, 0, tzinfo=timezone.utc)
DEFAULT_EXPIRY = "2027-03-01"
DEFAULT_ISSUED = "2026-01-01"

_counter = {"s": 0, "p": 0, "c": 0}


def iso(value):
    return value.isoformat()


def _next(prefix):
    _counter[prefix] += 1
    return _counter[prefix]


def make_supplier(api_post, user_id, name=None, license_no=None, **extra):
    n = _next("s")
    payload = {
        "name": name or f"合成供应商{n:02d}",
        "license_no": license_no or f"SYN-S-{n:04d}",
        "legal_rep": "合成法人",
        "address": "合成省合成市示例路1号",
        "contact": "合成联系人",
    }
    payload.update(extra)
    status, body = api_post("/api/suppliers/", payload, user_id)
    assert status == 201, (status, body)
    return body


def make_product(api_post, user_id, supplier_id, name=None, approval_no=None, **extra):
    n = _next("p")
    payload = {
        "supplier_id": supplier_id,
        "name": name or f"合成品种{n:02d}",
        "approval_no": approval_no or f"SYN-国药准字-{n:04d}",
        "specification": "10mg×12片",
    }
    payload.update(extra)
    status, body = api_post("/api/products/", payload, user_id)
    assert status == 201, (status, body)
    return body


def make_certificate(
    api_post,
    user_id,
    owner_type,
    owner_id,
    cert_type="药品经营许可证",
    certificate_no=None,
    issued_at=DEFAULT_ISSUED,
    expires_at=DEFAULT_EXPIRY,
    valid_months=None,
):
    n = _next("c")
    payload = {
        "owner_type": owner_type,
        "owner_id": owner_id,
        "cert_type": cert_type,
        "certificate_no": certificate_no or f"SYN-CERT-{n:04d}",
        "issued_at": issued_at,
    }
    if valid_months is not None:
        payload["valid_months"] = valid_months
    else:
        payload["expires_at"] = expires_at
    status, body = api_post("/api/certificates/", payload, user_id)
    assert status == 201, (status, body)
    return body


def initiate_first_deal(api_post, user_id, target_type, target_id, note=""):
    return api_post(
        "/api/first-deals/",
        {"target_type": target_type, "target_id": target_id, "note": note},
        user_id,
    )


def setup_supplier_with_cert(
    api_post,
    purchaser_id,
    quality_id,
    name="合成供应商甲",
    license_no="SYN-S-0001",
    cert_type="药品经营许可证",
    certificate_no="SYN-CERT-S-0001",
    issued_at=DEFAULT_ISSUED,
    expires_at=DEFAULT_EXPIRY,
    valid_months=None,
):
    supplier = make_supplier(api_post, purchaser_id, name=name, license_no=license_no)
    make_certificate(
        api_post,
        purchaser_id,
        "supplier",
        supplier["id"],
        cert_type=cert_type,
        certificate_no=certificate_no,
        issued_at=issued_at,
        expires_at=expires_at,
        valid_months=valid_months,
    )
    return supplier


def setup_approved_supplier(
    api_post,
    purchaser_id,
    quality_id,
    name="合成供应商甲",
    license_no="SYN-S-0001",
    cert_type="药品经营许可证",
    certificate_no="SYN-CERT-S-0001",
    issued_at=DEFAULT_ISSUED,
    expires_at=DEFAULT_EXPIRY,
    valid_months=None,
    approved=True,
):
    supplier = setup_supplier_with_cert(
        api_post,
        purchaser_id,
        quality_id,
        name=name,
        license_no=license_no,
        cert_type=cert_type,
        certificate_no=certificate_no,
        issued_at=issued_at,
        expires_at=expires_at,
        valid_months=valid_months,
    )
    if approved:
        s, application = initiate_first_deal(
            api_post, purchaser_id, "supplier", supplier["id"]
        )
        assert s == 201, (s, application)
        s2, body = api_post(
            f"/api/first-deals/{application['id']}/approve/", {}, quality_id
        )
        assert s2 == 200, (s2, body)
    return supplier


def setup_approved_product(
    api_post,
    purchaser_id,
    quality_id,
    supplier_id,
    name="合成品种甲",
    approval_no="SYN-国药准字-0001",
    cert_type="药品注册证",
    certificate_no="SYN-CERT-P-0001",
    issued_at=DEFAULT_ISSUED,
    expires_at=DEFAULT_EXPIRY,
    valid_months=None,
    approved=True,
):
    product = make_product(
        api_post, purchaser_id, supplier_id, name=name, approval_no=approval_no
    )
    make_certificate(
        api_post,
        purchaser_id,
        "product",
        product["id"],
        cert_type=cert_type,
        certificate_no=certificate_no,
        issued_at=issued_at,
        expires_at=expires_at,
        valid_months=valid_months,
    )
    if approved:
        s, application = initiate_first_deal(
            api_post, purchaser_id, "product", product["id"]
        )
        assert s == 201, (s, application)
        s2, body = api_post(
            f"/api/first-deals/{application['id']}/approve/", {}, quality_id
        )
        assert s2 == 200, (s2, body)
    return product


def approve_change(api_post, quality_id, purchaser_id, target_type, target_id, changes, reason="变更审批"):
    status, request = api_post(
        "/api/change-requests/",
        {
            "target_type": target_type,
            "target_id": target_id,
            "changes": changes,
            "reason": reason,
        },
        purchaser_id,
    )
    assert status == 201, (status, request)
    status2, body = api_post(
        f"/api/change-requests/{request['id']}/approve/", {}, quality_id
    )
    return request, status2, body
