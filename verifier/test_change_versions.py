"""变更与版本 6 例：关键项审批、审批中旧值、通过新版本、驳回不变、旧证归档、按编号还原。"""
from helpers import (
    approve_change,
    make_certificate,
    setup_approved_product,
    setup_approved_supplier,
)


def _archives(api_get, user_id, target_type, target_id):
    status, body = api_get(
        "/api/archives/", user_id, params={"target_type": target_type, "target_id": target_id}
    )
    assert status == 200, (status, body)
    return body["items"]


def test_key_field_change_creates_pending_request(api_post, api_get, purchaser, quality):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商变甲", license_no="SYN-CV-0001",
        certificate_no="SYN-CERT-CV-0001",
    )
    status, request = api_post(
        "/api/change-requests/",
        {
            "target_type": "supplier",
            "target_id": supplier["id"],
            "changes": {"name": "合成供应商变甲-新", "license_no": "SYN-CV-0001-NEW"},
            "reason": "关键登记项变更",
        },
        purchaser.id,
    )
    assert status == 201, (status, request)
    assert request["status"] == "pending"
    assert request["target_type"] == "supplier" and request["target_id"] == supplier["id"]
    s1, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert s1 == 200
    assert detail["name"] == "合成供应商变甲"
    assert detail["license_no"] == "SYN-CV-0001"
    assert detail["version"] == 1
    items = _archives(api_get, purchaser.id, "supplier", supplier["id"])
    assert [(a["version"], a["status"]) for a in items] == [(1, "active")]
    assert items[0]["data"]["name"] == "合成供应商变甲"

    s2, bad = api_post(
        "/api/change-requests/",
        {"target_type": "supplier", "target_id": supplier["id"], "changes": {"unknown_field": "x"}},
        purchaser.id,
    )
    assert s2 == 422, (s2, bad)
    assert "error" in bad


def test_pending_change_keeps_old_value(api_post, api_get, purchaser, quality):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商变乙", license_no="SYN-CV-0002",
        certificate_no="SYN-CERT-CV-0002",
    )
    product = setup_approved_product(
        api_post, purchaser.id, quality.id, supplier["id"], name="合成品种变乙", approval_no="SYN-CV-AP-0002",
        certificate_no="SYN-CERT-CV-0003",
    )
    status, request = api_post(
        "/api/change-requests/",
        {
            "target_type": "supplier",
            "target_id": supplier["id"],
            "changes": {"name": "审批中新名称不应生效"},
            "reason": "审批中旧值验证",
        },
        purchaser.id,
    )
    assert status == 201, (status, request)
    s1, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail["name"] == "合成供应商变乙"
    assert detail["version"] == 1
    s2, order = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 2, "unit_price": 500},
        purchaser.id,
    )
    assert s2 == 201, (s2, order)
    assert order["snapshot"]["supplier"]["name"] == "合成供应商变乙"
    assert order["supplier_version"] == 1


def test_approved_change_uses_new_version_for_new_orders(api_post, api_get, purchaser, quality):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商变丙", license_no="SYN-CV-0003",
        certificate_no="SYN-CERT-CV-0004",
    )
    product = setup_approved_product(
        api_post, purchaser.id, quality.id, supplier["id"], name="合成品种变丙", approval_no="SYN-CV-AP-0003",
        certificate_no="SYN-CERT-CV-0005",
    )
    s1, request, s2, body = _change_and_approve(
        api_post, purchaser.id, quality.id, "supplier", supplier["id"],
        {"name": "合成供应商变丙-新版", "license_no": "SYN-CV-0003-NEW"},
    )
    assert s2 == 200, (s2, body)
    s3, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail["name"] == "合成供应商变丙-新版"
    assert detail["license_no"] == "SYN-CV-0003-NEW"
    assert detail["version"] == 2
    items = _archives(api_get, purchaser.id, "supplier", supplier["id"])
    assert [(a["version"], a["status"]) for a in items] == [(1, "archived"), (2, "active")], items
    assert items[0]["data"]["name"] == "合成供应商变丙"
    assert items[1]["data"]["name"] == "合成供应商变丙-新版"

    s4, order = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 2, "unit_price": 500},
        purchaser.id,
    )
    assert s4 == 201, (s4, order)
    assert order["supplier_version"] == 2
    assert order["snapshot"]["supplier"]["name"] == "合成供应商变丙-新版"
    assert order["snapshot"]["supplier"]["version"] == 2
    assert order["snapshot"]["product"]["version"] == 1


def _change_and_approve(api_post, purchaser_id, quality_id, target_type, target_id, changes):
    s1, request = api_post(
        "/api/change-requests/",
        {
            "target_type": target_type,
            "target_id": target_id,
            "changes": changes,
            "reason": "变更审批",
        },
        purchaser_id,
    )
    assert s1 == 201, (s1, request)
    s2, body = api_post(f"/api/change-requests/{request['id']}/approve/", {}, quality_id)
    return s1, request, s2, body


def test_rejected_change_leaves_target_unchanged(api_post, api_get, purchaser, quality):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商变丁", license_no="SYN-CV-0004",
        certificate_no="SYN-CERT-CV-0006",
    )
    s1, request = api_post(
        "/api/change-requests/",
        {
            "target_type": "supplier",
            "target_id": supplier["id"],
            "changes": {"name": "被驳回的新名称"},
            "reason": "驳回验证",
        },
        purchaser.id,
    )
    assert s1 == 201, (s1, request)
    s2, body = api_post(
        f"/api/change-requests/{request['id']}/reject/", {"reason": "依据不足"}, quality.id
    )
    assert s2 == 200, (s2, body)
    assert body["status"] == "rejected"
    s3, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail["name"] == "合成供应商变丁"
    assert detail["version"] == 1
    items = _archives(api_get, purchaser.id, "supplier", supplier["id"])
    assert [(a["version"], a["status"]) for a in items] == [(1, "active")], items


def test_archived_certificate_is_queryable(api_post, api_get, purchaser, quality):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商变戊", license_no="SYN-CV-0005",
        cert_type="药品经营许可证", certificate_no="SYN-CERT-CV-OLD", expires_at="2027-03-01",
    )
    s1, certs = api_get(
        "/api/certificates/", purchaser.id,
        params={"owner_type": "supplier", "owner_id": supplier["id"]},
    )
    old_cert = certs["items"][0]

    s2, new_cert = api_post(
        "/api/certificates/",
        {
            "owner_type": "supplier",
            "owner_id": supplier["id"],
            "cert_type": "药品经营许可证",
            "certificate_no": "SYN-CERT-CV-NEW",
            "issued_at": "2026-03-01",
            "expires_at": "2028-03-01",
        },
        purchaser.id,
    )
    assert s2 == 201, (s2, new_cert)
    assert new_cert["id"] != old_cert["id"]

    s3, valid_only = api_get(
        "/api/certificates/", purchaser.id,
        params={"owner_type": "supplier", "owner_id": supplier["id"]},
    )
    assert [c["certificate_no"] for c in valid_only["items"]] == ["SYN-CERT-CV-NEW"]
    s4, all_items = api_get(
        "/api/certificates/", purchaser.id,
        params={"owner_type": "supplier", "owner_id": supplier["id"], "include_archived": 1},
    )
    by_no = {c["certificate_no"]: c for c in all_items["items"]}
    assert by_no["SYN-CERT-CV-OLD"]["status"] == "archived"
    assert by_no["SYN-CERT-CV-NEW"]["status"] == "valid"
    s5, old_detail = api_get(f"/api/certificates/{old_cert['id']}/", purchaser.id)
    assert s5 == 200
    assert old_detail["status"] == "archived"
    assert old_detail["certificate_no"] == "SYN-CERT-CV-OLD"


def test_restore_archive_version_by_number(api_post, api_get, purchaser, quality):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name="合成供应商变己", license_no="SYN-CV-0006",
        certificate_no="SYN-CERT-CV-0007",
    )
    s1, request, s2, body = _change_and_approve(
        api_post, purchaser.id, quality.id, "supplier", supplier["id"],
        {"name": "合成供应商变己-新版", "license_no": "SYN-CV-0006-NEW"},
    )
    assert s2 == 200, (s2, body)
    s3, detail = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail["version"] == 2 and detail["name"] == "合成供应商变己-新版"

    s4, restored = api_post(
        "/api/archives/restore/",
        {"target_type": "supplier", "target_id": supplier["id"], "version": 1},
        quality.id,
    )
    assert s4 == 200, (s4, restored)
    assert restored.get("restored_from") == 1
    s5, detail2 = api_get(f"/api/suppliers/{supplier['id']}/", purchaser.id)
    assert detail2["name"] == "合成供应商变己"
    assert detail2["license_no"] == "SYN-CV-0006"
    assert detail2["version"] == 3
    items = _archives(api_get, purchaser.id, "supplier", supplier["id"])
    assert [(a["version"], a["status"]) for a in items] == [
        (1, "archived"), (2, "archived"), (3, "active")
    ], items
    assert items[2]["data"]["name"] == "合成供应商变己"
    assert items[1]["data"]["name"] == "合成供应商变己-新版"
