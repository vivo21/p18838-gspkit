"""gspkit v2 业务层：首营审批与岗位分离、过期冻结、分级预警、版本变更、快照与审计。"""
import calendar
from datetime import date, timedelta

from django.db import transaction

from . import clock
from .models import (
    ArchiveVersion,
    AuditLog,
    Certificate,
    ChangeRequest,
    ExpiryAlert,
    FirstDeal,
    InboundOrder,
    Product,
    PurchaseOrder,
    Supplier,
    User,
)


class ServiceError(Exception):
    def __init__(self, status: int, error: str, detail: str):
        super().__init__(detail)
        self.status = status
        self.error = error
        self.detail = detail


SUPPLIER_FIELDS = ("name", "license_no", "legal_rep", "address", "contact")
PRODUCT_FIELDS = ("name", "approval_no", "specification", "supplier_id")
KEY_FIELDS = {"supplier": SUPPLIER_FIELDS, "product": PRODUCT_FIELDS}
REQUIRED_FIELDS = {
    "supplier": ("name", "license_no"),
    "product": ("name", "approval_no", "supplier_id"),
}


def add_months(value: date, months: int) -> date:
    """按自然月推进，月末不足时取当月最后一天。"""
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def compute_expiry(issued_at: date, valid_months: int) -> date:
    """到期日 = 起始日 + 有效期月数 - 1 天（含起始日）。"""
    return add_months(issued_at, valid_months) - timedelta(days=1)


def supplier_data(s: Supplier) -> dict:
    return {
        "name": s.name,
        "license_no": s.license_no,
        "legal_rep": s.legal_rep,
        "address": s.address,
        "contact": s.contact,
    }


def product_data(p: Product) -> dict:
    return {
        "name": p.name,
        "approval_no": p.approval_no,
        "specification": p.specification,
        "supplier_id": p.supplier_id,
    }


def target_model(target_type: str):
    if target_type == "supplier":
        return Supplier
    if target_type == "product":
        return Product
    raise ServiceError(422, "VALIDATION", "target_type 只能是 supplier 或 product")


def target_data(target) -> dict:
    if isinstance(target, Supplier):
        return supplier_data(target)
    return product_data(target)


def audit(actor, action: str, object_type: str, object_id: int, before=None, after=None):
    AuditLog.objects.create(
        actor=actor,
        action=action,
        object_type=object_type,
        object_id=object_id,
        before=before or {},
        after=after or {},
    )


# 第二实现：状态机转移表 + 对照条件更新（compare-and-set）。
FIRST_DEAL_TRANSITIONS = {
    "pending": ("approved", "rejected"),
    "rejected": ("pending",),
    "approved": (),
}
CHANGE_TRANSITIONS = {
    "pending": ("approved", "rejected"),
    "rejected": (),
    "approved": (),
}


def _transition(model, pk, expected_state, new_state, **fields):
    table = FIRST_DEAL_TRANSITIONS if model is FirstDeal else CHANGE_TRANSITIONS
    if new_state not in table.get(expected_state, ()):
        raise ServiceError(
            409, "INVALID_STATE", f"状态机不允许 {expected_state} -> {new_state}"
        )
    rows = model.objects.filter(pk=pk, status=expected_state).update(
        status=new_state, **fields
    )
    if rows != 1:
        raise ServiceError(409, "INVALID_STATE", "状态已变化，条件更新未命中")
    return rows


def _cas_update(model, pk, expected, fields):
    rows = model.objects.filter(pk=pk, **expected).update(**fields)
    if rows != 1:
        raise ServiceError(409, "CONFLICT", "条件更新未命中，目标状态已变化")
    return rows


def initialize_archive(target_type: str, target_id: int, data: dict, actor, action: str):
    ArchiveVersion.objects.create(
        target_type=target_type,
        target_id=target_id,
        version=1,
        data=data,
        status="active",
        created_by=actor,
    )
    audit(actor, action, target_type, target_id, {}, data)


def register_certificate(
    actor,
    owner_type: str,
    owner_id: int,
    cert_type: str,
    certificate_no: str,
    issued_at: date,
    expires_at: date,
    valid_months=None,
) -> Certificate:
    with transaction.atomic():
        history = Certificate.objects.select_for_update().filter(
            owner_type=owner_type, owner_id=owner_id, cert_type=cert_type
        )
        previous = list(history.filter(status="valid"))
        max_version = (
            history.order_by("-version").values_list("version", flat=True).first() or 0
        )
        cert = Certificate.objects.create(
            owner_type=owner_type,
            owner_id=owner_id,
            cert_type=cert_type,
            certificate_no=certificate_no,
            issued_at=issued_at,
            expires_at=expires_at,
            valid_months=valid_months,
            status="valid",
            version=max_version + 1,
        )
        if previous:
            Certificate.objects.filter(id__in=[c.id for c in previous]).update(
                status="archived", replaced_by=cert.id
            )
        audit(
            actor,
            "certificate.create",
            owner_type,
            owner_id,
            {},
            {
                "certificate_id": cert.id,
                "cert_type": cert_type,
                "certificate_no": certificate_no,
                "expires_at": expires_at.isoformat(),
                "version": cert.version,
            },
        )
        return cert


def active_certificates(owner_type: str, owner_id: int):
    return Certificate.objects.filter(
        owner_type=owner_type, owner_id=owner_id, status="valid"
    )


def valid_certificates(owner_type: str, owner_id: int, today: date):
    certs = list(active_certificates(owner_type, owner_id))
    if not certs:
        return False, "CERTIFICATE_MISSING"
    if any(c.expires_at < today for c in certs):
        return False, "CERTIFICATE_EXPIRED"
    return True, None


def certificate_summary(owner_type: str, owner_id: int):
    return [
        {
            "id": c.id,
            "cert_type": c.cert_type,
            "certificate_no": c.certificate_no,
            "issued_at": c.issued_at.isoformat(),
            "expires_at": c.expires_at.isoformat(),
            "version": c.version,
        }
        for c in active_certificates(owner_type, owner_id).order_by("id")
    ]


def _change_value(target_type: str, field: str, value):
    if field == "supplier_id":
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise ServiceError(422, "VALIDATION", "supplier_id 必须是整数")
        if value <= 0:
            raise ServiceError(422, "VALIDATION", "supplier_id 必须为正整数")
        return value
    if not isinstance(value, str):
        raise ServiceError(422, "VALIDATION", f"{field} 必须是字符串")
    value = value.strip()
    if field in REQUIRED_FIELDS[target_type] and not value:
        raise ServiceError(422, "VALIDATION", f"{field} 不能为空")
    return value


def initiate_first_deal(actor, target_type: str, target_id: int, note: str = "") -> FirstDeal:
    with transaction.atomic():
        if target_type not in ("supplier", "product"):
            raise ServiceError(422, "VALIDATION", "target_type 只能是 supplier 或 product")
        model = target_model(target_type)
        target = model.objects.select_for_update().filter(pk=target_id).first()
        if target is None:
            raise ServiceError(404, "NOT_FOUND", "目标对象不存在")
        if target.first_deal_status == "approved" and not target.frozen:
            raise ServiceError(409, "CONFLICT", "已通过首营审批，无需重复发起")
        if FirstDeal.objects.filter(
            target_type=target_type, target_id=target_id, status="pending"
        ).exists():
            raise ServiceError(409, "PENDING_EXISTS", "已有待审核的首营申请")
        application = FirstDeal.objects.create(
            target_type=target_type,
            target_id=target_id,
            initiated_by=actor,
            status="pending",
            note=note or "",
        )
        before = {"first_deal_status": target.first_deal_status, "frozen": target.frozen}
        if target.first_deal_status != "approved":
            target.first_deal_status = "pending"
            target.save(update_fields=["first_deal_status"])
        audit(
            actor,
            "first_deal.create",
            target_type,
            target_id,
            before,
            {"application_id": application.id, "first_deal_status": target.first_deal_status},
        )
        return application


def approve_first_deal(actor, application_id: int) -> FirstDeal:
    if actor.role != "quality":
        raise ServiceError(403, "FORBIDDEN", "只有质量负责人可以审核首营")
    with transaction.atomic():
        application = (
            FirstDeal.objects.select_for_update().filter(pk=application_id).first()
        )
        if application is None:
            raise ServiceError(404, "NOT_FOUND", "首营申请不存在")
        if application.initiated_by_id == actor.id or application.decided_by_id == actor.id:
            raise ServiceError(403, "FORBIDDEN", "申请人不得自审")
        if application.status != "pending":
            raise ServiceError(409, "INVALID_STATE", "只有待审核申请可以批准")
        model = target_model(application.target_type)
        target = model.objects.select_for_update().filter(pk=application.target_id).first()
        if target is None:
            raise ServiceError(404, "NOT_FOUND", "目标对象不存在")
        today = clock.today()
        if application.target_type == "product":
            supplier = (
                Supplier.objects.select_for_update().filter(pk=target.supplier_id).first()
            )
            if supplier is None or supplier.first_deal_status != "approved" or supplier.frozen:
                raise ServiceError(409, "NOT_APPROVED", "供应商未通过首营审批或已冻结")
            ok, code = valid_certificates("supplier", supplier.id, today)
            if not ok:
                raise ServiceError(
                    409, code, "供应商证照缺失或已过期，不能批准品种首营"
                )
        ok, code = valid_certificates(application.target_type, application.target_id, today)
        if not ok:
            raise ServiceError(409, code, "目标证照缺失或已过期，不能批准首营")

        before = {
            "first_deal_status": target.first_deal_status,
            "frozen": target.frozen,
            "frozen_reason": target.frozen_reason,
        }
        _transition(
            FirstDeal,
            application.id,
            "pending",
            "approved",
            decided_by=actor,
            decided_at=clock.now(),
        )
        _cas_update(
            model,
            target.id,
            {"first_deal_status": target.first_deal_status},
            {"first_deal_status": "approved", "frozen": False, "frozen_reason": ""},
        )
        target.refresh_from_db()
        application.refresh_from_db()

        if application.target_type == "supplier":
            for product in Product.objects.select_for_update().filter(supplier_id=target.id):
                ok_p, _ = valid_certificates("product", product.id, today)
                if product.first_deal_status == "approved" and ok_p and product.frozen:
                    p_before = {"frozen": product.frozen, "frozen_reason": product.frozen_reason}
                    _cas_update(
                        Product,
                        product.id,
                        {"frozen": True},
                        {"frozen": False, "frozen_reason": ""},
                    )
                    audit(
                        actor,
                        "product.unfreeze",
                        "product",
                        product.id,
                        p_before,
                        {"frozen": False, "reason": "supplier_renewal_approved"},
                    )
        audit(
            actor,
            "first_deal.approve",
            application.target_type,
            application.target_id,
            before,
            {
                "application_id": application.id,
                "first_deal_status": target.first_deal_status,
                "frozen": target.frozen,
            },
        )
        return application


def reject_first_deal(actor, application_id: int, reason: str = "") -> FirstDeal:
    if actor.role != "quality":
        raise ServiceError(403, "FORBIDDEN", "只有质量负责人可以驳回首营")
    with transaction.atomic():
        application = (
            FirstDeal.objects.select_for_update().filter(pk=application_id).first()
        )
        if application is None:
            raise ServiceError(404, "NOT_FOUND", "首营申请不存在")
        if application.initiated_by_id == actor.id:
            raise ServiceError(403, "FORBIDDEN", "申请人不得自审")
        if application.status != "pending":
            raise ServiceError(409, "INVALID_STATE", "只有待审核申请可以驳回")
        model = target_model(application.target_type)
        target = model.objects.select_for_update().filter(pk=application.target_id).first()
        _transition(
            FirstDeal,
            application.id,
            "pending",
            "rejected",
            decision_reason=reason or "",
            decided_by=actor,
            decided_at=clock.now(),
        )
        before = {"first_deal_status": target.first_deal_status} if target else {}
        if target is not None and target.first_deal_status == "pending":
            _cas_update(
                model,
                target.id,
                {"first_deal_status": "pending"},
                {"first_deal_status": "rejected"},
            )
            target.refresh_from_db()
        application.refresh_from_db()
        audit(
            actor,
            "first_deal.reject",
            application.target_type,
            application.target_id,
            before,
            {"application_id": application.id, "reason": reason or "",
             "first_deal_status": target.first_deal_status if target else None},
        )
        return application


def resubmit_first_deal(actor, application_id: int, note=None) -> FirstDeal:
    with transaction.atomic():
        application = (
            FirstDeal.objects.select_for_update().filter(pk=application_id).first()
        )
        if application is None:
            raise ServiceError(404, "NOT_FOUND", "首营申请不存在")
        if application.initiated_by_id != actor.id:
            raise ServiceError(403, "FORBIDDEN", "只有申请人可以修改再提")
        if application.status != "rejected":
            raise ServiceError(409, "INVALID_STATE", "只有被驳回申请可以修改再提")
        old_status = application.status
        transition_fields = {
            "decision_reason": "",
            "decided_by": None,
            "decided_at": None,
        }
        if note is not None:
            transition_fields["note"] = note
        _transition(FirstDeal, application.id, "rejected", "pending", **transition_fields)
        model = target_model(application.target_type)
        target = model.objects.select_for_update().filter(pk=application.target_id).first()
        if target is not None and target.first_deal_status == "rejected":
            _cas_update(
                model,
                target.id,
                {"first_deal_status": "rejected"},
                {"first_deal_status": "pending"},
            )
        application.refresh_from_db()
        audit(
            actor,
            "first_deal.resubmit",
            application.target_type,
            application.target_id,
            {"application_id": application.id, "status": old_status},
            {"application_id": application.id, "status": "pending"},
        )
        return application


def create_change_request(actor, target_type: str, target_id: int, changes, reason: str = "") -> ChangeRequest:
    if target_type not in ("supplier", "product"):
        raise ServiceError(422, "VALIDATION", "target_type 只能是 supplier 或 product")
    if not isinstance(changes, dict) or not changes:
        raise ServiceError(422, "VALIDATION", "changes 必须是非空对象")
    allowed = set(KEY_FIELDS[target_type])
    unknown = sorted(set(changes) - allowed)
    if unknown:
        raise ServiceError(422, "VALIDATION", "存在不可变更的字段: " + ", ".join(unknown))
    normalized = {
        field: _change_value(target_type, field, value)
        for field, value in changes.items()
    }
    if "supplier_id" in normalized:
        if not Supplier.objects.filter(pk=normalized["supplier_id"]).exists():
            raise ServiceError(422, "VALIDATION", "supplier_id 指向的供应商不存在")
    with transaction.atomic():
        model = target_model(target_type)
        target = model.objects.select_for_update().filter(pk=target_id).first()
        if target is None:
            raise ServiceError(404, "NOT_FOUND", "目标对象不存在")
        if ChangeRequest.objects.filter(
            target_type=target_type, target_id=target_id, status="pending"
        ).exists():
            raise ServiceError(409, "PENDING_EXISTS", "该对象已有待审批的变更申请")
        old_data = target_data(target)
        request = ChangeRequest.objects.create(
            target_type=target_type,
            target_id=target_id,
            requested_by=actor,
            changes=normalized,
            reason=reason or "",
            status="pending",
        )
        audit(
            actor,
            "change_request.create",
            target_type,
            target_id,
            old_data,
            {"request_id": request.id, "changes": normalized},
        )
        return request


def approve_change_request(actor, request_id: int) -> ChangeRequest:
    if actor.role != "quality":
        raise ServiceError(403, "FORBIDDEN", "只有质量负责人可以审批变更")
    with transaction.atomic():
        request = (
            ChangeRequest.objects.select_for_update().filter(pk=request_id).first()
        )
        if request is None:
            raise ServiceError(404, "NOT_FOUND", "变更申请不存在")
        if request.requested_by_id == actor.id:
            raise ServiceError(403, "FORBIDDEN", "申请人不得自审")
        if request.status != "pending":
            raise ServiceError(409, "INVALID_STATE", "只有待审批变更可以批准")
        model = target_model(request.target_type)
        target = model.objects.select_for_update().filter(pk=request.target_id).first()
        if target is None:
            raise ServiceError(404, "NOT_FOUND", "目标对象不存在")
        before = target_data(target)
        fields_to_apply = {}
        for field, value in request.changes.items():
            if field == "supplier_id" and request.target_type == "product":
                if not Supplier.objects.filter(pk=value).exists():
                    raise ServiceError(422, "VALIDATION", "supplier_id 指向的供应商不存在")
                fields_to_apply["supplier_id"] = value
            else:
                fields_to_apply[field] = value
        old_version = target.version
        new_version = old_version + 1
        _cas_update(
            model,
            target.id,
            {"version": old_version},
            {"version": new_version, **fields_to_apply},
        )
        ArchiveVersion.objects.filter(
            target_type=request.target_type, target_id=request.target_id, status="active"
        ).update(status="archived")
        target.refresh_from_db()
        after = target_data(target)
        ArchiveVersion.objects.create(
            target_type=request.target_type,
            target_id=request.target_id,
            version=new_version,
            data=after,
            status="active",
            created_by=actor,
        )
        _transition(
            ChangeRequest,
            request.id,
            "pending",
            "approved",
            decided_by=actor,
            decided_at=clock.now(),
            applied_version=new_version,
        )
        request.refresh_from_db()
        audit(
            actor,
            "change_request.approve",
            request.target_type,
            request.target_id,
            before,
            after,
        )
        return request


def reject_change_request(actor, request_id: int, reason: str = "") -> ChangeRequest:
    if actor.role != "quality":
        raise ServiceError(403, "FORBIDDEN", "只有质量负责人可以审批变更")
    with transaction.atomic():
        request = (
            ChangeRequest.objects.select_for_update().filter(pk=request_id).first()
        )
        if request is None:
            raise ServiceError(404, "NOT_FOUND", "变更申请不存在")
        if request.requested_by_id == actor.id:
            raise ServiceError(403, "FORBIDDEN", "申请人不得自审")
        if request.status != "pending":
            raise ServiceError(409, "INVALID_STATE", "只有待审批变更可以驳回")
        _transition(
            ChangeRequest,
            request.id,
            "pending",
            "rejected",
            decision_reason=reason or "",
            decided_by=actor,
            decided_at=clock.now(),
        )
        request.refresh_from_db()
        model = target_model(request.target_type)
        target = model.objects.filter(pk=request.target_id).first()
        old_data = target_data(target) if target else {}
        audit(
            actor,
            "change_request.reject",
            request.target_type,
            request.target_id,
            old_data,
            {"request_id": request.id, "status": "rejected", "reason": reason or ""},
        )
        return request


def restore_archive(actor, target_type: str, target_id: int, version: int) -> dict:
    if actor.role != "quality":
        raise ServiceError(403, "FORBIDDEN", "只有质量负责人可以还原历史版本")
    with transaction.atomic():
        model = target_model(target_type)
        target = model.objects.select_for_update().filter(pk=target_id).first()
        if target is None:
            raise ServiceError(404, "NOT_FOUND", "目标对象不存在")
        archive = ArchiveVersion.objects.filter(
            target_type=target_type, target_id=target_id, version=version
        ).first()
        if archive is None:
            raise ServiceError(404, "NOT_FOUND", "档案版本不存在")
        before = target_data(target)
        data = dict(archive.data)
        old_version = target.version
        new_version = old_version + 1
        fields_to_apply = {}
        for field in KEY_FIELDS[target_type]:
            if field in data:
                if field == "supplier_id" and target_type == "product":
                    if not Supplier.objects.filter(pk=data[field]).exists():
                        raise ServiceError(422, "VALIDATION", "档案版本中的供应商已不存在")
                    fields_to_apply["supplier_id"] = data[field]
                else:
                    fields_to_apply[field] = data[field]
        _cas_update(
            model,
            target.id,
            {"version": old_version},
            {"version": new_version, **fields_to_apply},
        )
        ArchiveVersion.objects.filter(
            target_type=target_type, target_id=target_id, status="active"
        ).update(status="archived")
        target.refresh_from_db()
        after = target_data(target)
        ArchiveVersion.objects.create(
            target_type=target_type,
            target_id=target_id,
            version=new_version,
            data=after,
            status="active",
            created_by=actor,
        )
        audit(
            actor,
            "archive.restore",
            target_type,
            target_id,
            before,
            {"restored_from": version, **after},
        )
        return {
            "target_type": target_type,
            "target_id": target_id,
            "restored_from": version,
            "version": new_version,
            "data": after,
        }


def expiry_scan(actor) -> dict:
    today = clock.today()
    created = 0
    frozen_suppliers = 0
    frozen_products = 0
    with transaction.atomic():
        certs = Certificate.objects.select_for_update().filter(status="valid").order_by("id")
        for cert in certs:
            days_left = (cert.expires_at - today).days
            if days_left < 0:
                _, was_created = ExpiryAlert.objects.get_or_create(
                    certificate=cert, level="expired", expires_at=cert.expires_at
                )
                if was_created:
                    created += 1
                if cert.owner_type == "supplier":
                    supplier = (
                        Supplier.objects.select_for_update().filter(pk=cert.owner_id).first()
                    )
                    if supplier is not None and not supplier.frozen:
                        supplier.frozen = True
                        supplier.frozen_reason = "certificate_expired"
                        supplier.save(update_fields=["frozen", "frozen_reason"])
                        frozen_suppliers += 1
                        audit(
                            actor,
                            "supplier.freeze",
                            "supplier",
                            supplier.id,
                            {"frozen": False},
                            {"frozen": True, "reason": "certificate_expired",
                             "certificate_id": cert.id},
                        )
                    for product in Product.objects.select_for_update().filter(
                        supplier_id=cert.owner_id
                    ):
                        if not product.frozen:
                            product.frozen = True
                            product.frozen_reason = "supplier_certificate_expired"
                            product.save(update_fields=["frozen", "frozen_reason"])
                            frozen_products += 1
                            audit(
                                actor,
                                "product.freeze",
                                "product",
                                product.id,
                                {"frozen": False},
                                {"frozen": True, "reason": "supplier_certificate_expired",
                                 "certificate_id": cert.id},
                            )
                elif cert.owner_type == "product":
                    product = (
                        Product.objects.select_for_update().filter(pk=cert.owner_id).first()
                    )
                    if product is not None and not product.frozen:
                        product.frozen = True
                        product.frozen_reason = "certificate_expired"
                        product.save(update_fields=["frozen", "frozen_reason"])
                        frozen_products += 1
                        audit(
                            actor,
                            "product.freeze",
                            "product",
                            product.id,
                            {"frozen": False},
                            {"frozen": True, "reason": "certificate_expired",
                             "certificate_id": cert.id},
                        )
            else:
                if days_left <= 7:
                    level = "7"
                elif days_left <= 30:
                    level = "30"
                elif days_left <= 90:
                    level = "90"
                else:
                    continue
                _, was_created = ExpiryAlert.objects.get_or_create(
                    certificate=cert, level=level, expires_at=cert.expires_at
                )
                if was_created:
                    created += 1
    return {
        "alerts_created": created,
        "suppliers_frozen": frozen_suppliers,
        "products_frozen": frozen_products,
    }


def _check_available(supplier: Supplier, product: Product, today: date):
    if product.supplier_id != supplier.id:
        raise ServiceError(422, "VALIDATION", "品种不属于该供应商")
    if supplier.first_deal_status != "approved" or product.first_deal_status != "approved":
        raise ServiceError(409, "NOT_APPROVED", "供应商或品种未通过首营审批")
    if supplier.frozen or product.frozen:
        raise ServiceError(409, "FROZEN", "供应商或品种已冻结")
    ok, code = valid_certificates("supplier", supplier.id, today)
    if not ok:
        raise ServiceError(409, code, "供应商证照缺失或已过期")
    ok, code = valid_certificates("product", product.id, today)
    if not ok:
        raise ServiceError(409, code, "品种证照缺失或已过期")


def build_snapshot(supplier: Supplier, product: Product, today: date) -> dict:
    supplier_profile = supplier_data(supplier)
    supplier_profile["id"] = supplier.id
    supplier_profile["version"] = supplier.version
    product_profile = product_data(product)
    product_profile["id"] = product.id
    product_profile["version"] = product.version
    return {
        "supplier": supplier_profile,
        "product": product_profile,
        "supplier_certificates": certificate_summary("supplier", supplier.id),
        "product_certificates": certificate_summary("product", product.id),
        "taken_on": today.isoformat(),
    }


def create_purchase_order(
    actor, supplier_id: int, product_id: int, quantity: int, unit_price: int
) -> PurchaseOrder:
    with transaction.atomic():
        supplier = Supplier.objects.select_for_update().filter(pk=supplier_id).first()
        if supplier is None:
            raise ServiceError(404, "NOT_FOUND", "供应商不存在")
        product = Product.objects.select_for_update().filter(pk=product_id).first()
        if product is None:
            raise ServiceError(404, "NOT_FOUND", "品种不存在")
        today = clock.today()
        _check_available(supplier, product, today)
        snapshot = build_snapshot(supplier, product, today)
        order = PurchaseOrder.objects.create(
            supplier=supplier,
            product=product,
            quantity=quantity,
            unit_price=unit_price,
            supplier_version=supplier.version,
            product_version=product.version,
            snapshot=snapshot,
            created_by=actor,
        )
        audit(
            actor,
            "purchase_order.create",
            "purchase_order",
            order.id,
            {},
            {
                "supplier_id": supplier.id,
                "product_id": product.id,
                "quantity": quantity,
                "unit_price": unit_price,
                "supplier_version": supplier.version,
                "product_version": product.version,
            },
        )
        return order


def create_inbound(actor, supplier_id: int, product_id: int, quantity: int) -> InboundOrder:
    with transaction.atomic():
        supplier = Supplier.objects.select_for_update().filter(pk=supplier_id).first()
        if supplier is None:
            raise ServiceError(404, "NOT_FOUND", "供应商不存在")
        product = Product.objects.select_for_update().filter(pk=product_id).first()
        if product is None:
            raise ServiceError(404, "NOT_FOUND", "品种不存在")
        today = clock.today()
        _check_available(supplier, product, today)
        inbound = InboundOrder.objects.create(
            supplier=supplier,
            product=product,
            quantity=quantity,
            created_by=actor,
        )
        audit(
            actor,
            "inbound.create",
            "inbound_order",
            inbound.id,
            {},
            {
                "supplier_id": supplier.id,
                "product_id": product.id,
                "quantity": quantity,
            },
        )
        return inbound
