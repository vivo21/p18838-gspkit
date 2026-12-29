"""采购快照与审计 4 例：快照落单、历史不改、审计前后值/操作人、审计不可改删。"""
from django.db import DatabaseError, connection, transaction

from helpers import setup_approved_product, setup_approved_supplier


def _setup(api_post, purchaser, quality, suffix="甲"):
    supplier = setup_approved_supplier(
        api_post, purchaser.id, quality.id, name=f"合成供应商审{suffix}", license_no=f"SYN-PA-{suffix}",
        certificate_no=f"SYN-CERT-PA-S-{suffix}", expires_at="2027-03-01",
    )
    product = setup_approved_product(
        api_post, purchaser.id, quality.id, supplier["id"], name=f"合成品种审{suffix}",
        approval_no=f"SYN-PA-AP-{suffix}", certificate_no=f"SYN-CERT-PA-P-{suffix}", expires_at="2027-03-01",
    )
    return supplier, product


def test_purchase_order_stores_archive_version_snapshot(api_post, api_get, purchaser, quality):
    supplier, product = _setup(api_post, purchaser, quality, "甲")
    status, order = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 10, "unit_price": 1250},
        purchaser.id,
    )
    assert status == 201, (status, order)
    assert order["supplier_version"] == 1
    assert order["product_version"] == 1
    snapshot = order["snapshot"]
    assert snapshot["supplier"]["name"] == "合成供应商审甲"
    assert snapshot["supplier"]["version"] == 1
    assert snapshot["product"]["name"] == "合成品种审甲"
    assert snapshot["product"]["version"] == 1
    scerts = snapshot["supplier_certificates"]
    pcerts = snapshot["product_certificates"]
    assert any(c["certificate_no"] == "SYN-CERT-PA-S-甲" and c["expires_at"] == "2027-03-01" for c in scerts)
    assert any(c["certificate_no"] == "SYN-CERT-PA-P-甲" and c["expires_at"] == "2027-03-01" for c in pcerts)

    s2, detail = api_get(f"/api/purchase-orders/{order['id']}/", purchaser.id)
    assert s2 == 200, (s2, detail)
    assert detail["snapshot"]["supplier"]["name"] == "合成供应商审甲"
    assert detail["supplier_version"] == 1
    assert detail["product_version"] == 1

    s3, new_cert = api_post(
        "/api/certificates/",
        {
            "owner_type": "supplier",
            "owner_id": supplier["id"],
            "cert_type": "药品经营许可证",
            "certificate_no": "SYN-CERT-PA-S-甲-RENEW",
            "issued_at": "2026-03-01",
            "expires_at": "2028-03-01",
        },
        purchaser.id,
    )
    assert s3 == 201, (s3, new_cert)
    s4, detail_after = api_get(f"/api/purchase-orders/{order['id']}/", purchaser.id)
    assert s4 == 200
    cert_nos_after = [c["certificate_no"] for c in detail_after["snapshot"]["supplier_certificates"]]
    assert "SYN-CERT-PA-S-甲" in cert_nos_after
    assert "SYN-CERT-PA-S-甲-RENEW" not in cert_nos_after


def test_later_change_does_not_alter_historical_order_display(api_post, api_get, purchaser, quality):
    supplier, product = _setup(api_post, purchaser, quality, "乙")
    s1, order1 = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 5, "unit_price": 300},
        purchaser.id,
    )
    assert s1 == 201, (s1, order1)
    assert order1["snapshot"]["supplier"]["name"] == "合成供应商审乙"

    s2, change = api_post(
        "/api/change-requests/",
        {
            "target_type": "supplier",
            "target_id": supplier["id"],
            "changes": {"name": "合成供应商审乙-改名后", "license_no": "SYN-PA-乙-NEW"},
            "reason": "后续变更",
        },
        purchaser.id,
    )
    assert s2 == 201, (s2, change)
    s3, approved = api_post(f"/api/change-requests/{change['id']}/approve/", {}, quality.id)
    assert s3 == 200, (s3, approved)

    s4, detail1 = api_get(f"/api/purchase-orders/{order1['id']}/", purchaser.id)
    assert s4 == 200
    assert detail1["snapshot"]["supplier"]["name"] == "合成供应商审乙"
    assert detail1["snapshot"]["supplier"]["license_no"] == "SYN-PA-乙"
    assert detail1["supplier_version"] == 1

    s5, order2 = api_post(
        "/api/purchase-orders/",
        {"supplier_id": supplier["id"], "product_id": product["id"], "quantity": 5, "unit_price": 300},
        purchaser.id,
    )
    assert s5 == 201, (s5, order2)
    assert order2["snapshot"]["supplier"]["name"] == "合成供应商审乙-改名后"
    assert order2["supplier_version"] == 2


def test_audit_records_before_after_and_actor(api_post, api_get, purchaser, quality):
    supplier, product = _setup(api_post, purchaser, quality, "丙")
    s1, change = api_post(
        "/api/change-requests/",
        {
            "target_type": "supplier",
            "target_id": supplier["id"],
            "changes": {"name": "合成供应商审丙-新版", "license_no": "SYN-PA-丙-NEW"},
            "reason": "审计前后值验证",
        },
        purchaser.id,
    )
    assert s1 == 201, (s1, change)
    s2, approved = api_post(f"/api/change-requests/{change['id']}/approve/", {}, quality.id)
    assert s2 == 200, (s2, approved)

    s3, body = api_get(
        "/api/audits/", quality.id,
        params={"object_type": "supplier", "object_id": supplier["id"]},
    )
    assert s3 == 200, (s3, body)
    items = body["items"]
    approve_logs = [a for a in items if a["action"] == "change_request.approve"]
    assert len(approve_logs) >= 1, items
    log = approve_logs[-1]
    assert log["actor_id"] == quality.id
    assert log["before"]["name"] == "合成供应商审丙"
    assert log["after"]["name"] == "合成供应商审丙-新版"
    assert log["before"]["license_no"] == "SYN-PA-丙"
    assert log["after"]["license_no"] == "SYN-PA-丙-NEW"

    create_logs = [a for a in items if a["action"] == "supplier.create"]
    assert len(create_logs) >= 1, items
    assert create_logs[0]["actor_id"] == purchaser.id


def test_audit_is_immutable(api_post, api_get, purchaser, quality):
    supplier, product = _setup(api_post, purchaser, quality, "丁")
    with connection.cursor() as cursor:
        cursor.execute("SELECT id, action FROM gsp_auditlog ORDER BY id LIMIT 1")
        row = cursor.fetchone()
    assert row is not None, "应有审计记录"
    audit_id, original_action = row
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM gsp_auditlog")
        count_before = cursor.fetchone()[0]

    update_failed = False
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE gsp_auditlog SET action = %s WHERE id = %s",
                    ["tampered", audit_id],
                )
    except DatabaseError:
        update_failed = True
    assert update_failed is True

    delete_failed = False
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM gsp_auditlog WHERE id = %s", [audit_id])
    except DatabaseError:
        delete_failed = True
    assert delete_failed is True

    with connection.cursor() as cursor:
        cursor.execute("SELECT action FROM gsp_auditlog WHERE id = %s", [audit_id])
        assert cursor.fetchone()[0] == original_action
        cursor.execute("SELECT COUNT(*) FROM gsp_auditlog")
        assert cursor.fetchone()[0] == count_before
