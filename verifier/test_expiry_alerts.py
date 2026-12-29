"""效期预警 5 例：90 天预警、30 天升级、7 天紧急、不重复、续期重算。"""
from helpers import make_certificate, make_supplier


def _scan(api_post, user_id):
    status, body = api_post("/api/expiry/scan/", {}, user_id)
    assert status == 200, (status, body)
    return body


def _alerts_for(api_get, user_id, owner_type, owner_id, certificate_id=None, level=None):
    params = {"owner_type": owner_type, "owner_id": owner_id}
    if certificate_id is not None:
        params["certificate_id"] = certificate_id
    if level is not None:
        params["level"] = level
    status, body = api_get("/api/alerts/", user_id, params=params)
    assert status == 200, (status, body)
    return body["items"]


def _supplier_with_cert(api_post, purchaser):
    supplier = make_supplier(api_post, purchaser.id, name="合成供应商警甲", license_no="SYN-AL-0001")
    cert = make_certificate(
        api_post, purchaser.id, "supplier", supplier["id"], cert_type="药品经营许可证",
        certificate_no="SYN-CERT-AL-0001", issued_at="2025-07-01", expires_at="2026-06-30",
    )
    return supplier, cert


def test_alert_90_days_before_expiry(api_post, api_get, purchaser, quality, set_now):
    supplier, cert = _supplier_with_cert(api_post, purchaser)
    set_now("2026-04-01T00:00:00+00:00")
    _scan(api_post, quality.id)
    items = _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=cert["id"])
    assert len(items) == 1, items
    alert = items[0]
    assert alert["level"] == "90"
    assert alert["certificate_id"] == cert["id"]
    assert alert["expires_at"] == "2026-06-30"


def test_alert_30_days_escalation(api_post, api_get, purchaser, quality, set_now):
    supplier, cert = _supplier_with_cert(api_post, purchaser)
    set_now("2026-03-31T00:00:00+00:00")
    _scan(api_post, quality.id)
    assert _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=cert["id"]) == []
    set_now("2026-05-31T00:00:00+00:00")
    _scan(api_post, quality.id)
    items = _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=cert["id"])
    assert [a["level"] for a in items] == ["30"], items
    assert items[0]["expires_at"] == "2026-06-30"


def test_alert_7_days_urgent(api_post, api_get, purchaser, quality, set_now):
    supplier, cert = _supplier_with_cert(api_post, purchaser)
    set_now("2026-06-23T00:00:00+00:00")
    _scan(api_post, quality.id)
    items = _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=cert["id"], level="7")
    assert len(items) == 1, items
    assert items[0]["expires_at"] == "2026-06-30"


def test_duplicate_scan_does_not_duplicate_alert(api_post, api_get, purchaser, quality, set_now):
    supplier, cert = _supplier_with_cert(api_post, purchaser)
    set_now("2026-06-23T00:00:00+00:00")
    _scan(api_post, quality.id)
    _scan(api_post, quality.id)
    _scan(api_post, quality.id)
    items = _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=cert["id"])
    assert len(items) == 1, items
    assert items[0]["level"] == "7"


def test_renewal_recalculates_alerts_by_new_expiry(api_post, api_get, purchaser, quality, set_now):
    supplier, old_cert = _supplier_with_cert(api_post, purchaser)
    set_now("2026-06-23T00:00:00+00:00")
    _scan(api_post, quality.id)
    old_items = _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=old_cert["id"])
    assert [a["level"] for a in old_items] == ["7"]

    status, new_cert = api_post(
        "/api/certificates/",
        {
            "owner_type": "supplier",
            "owner_id": supplier["id"],
            "cert_type": "药品经营许可证",
            "certificate_no": "SYN-CERT-AL-0001-RENEW",
            "issued_at": "2026-06-23",
            "expires_at": "2027-06-23",
        },
        purchaser.id,
    )
    assert status == 201, (status, new_cert)
    assert new_cert["id"] != old_cert["id"]

    set_now("2026-06-23T00:00:00+00:00")
    _scan(api_post, quality.id)
    new_items_now = _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=new_cert["id"])
    assert new_items_now == [], new_items_now

    set_now("2027-06-16T00:00:00+00:00")
    _scan(api_post, quality.id)
    new_items_later = _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=new_cert["id"])
    assert [a["level"] for a in new_items_later] == ["7"], new_items_later
    assert new_items_later[0]["expires_at"] == "2027-06-23"

    old_items_after = _alerts_for(api_get, quality.id, "supplier", supplier["id"], certificate_id=old_cert["id"])
    assert [a["level"] for a in old_items_after] == ["7"]
