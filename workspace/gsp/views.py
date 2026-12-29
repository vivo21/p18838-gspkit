"""gspkit v2 HTTP JSON API：首营、冻结、预警、变更版本、采购快照、审计与既有建档接口。"""
import json
from datetime import date, datetime
from functools import wraps

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from . import clock, services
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
from .services import ServiceError, add_months, compute_expiry


class ApiError(Exception):
    def __init__(self, status: int, error: str, detail: str):
        super().__init__(detail)
        self.status = status
        self.error = error
        self.detail = detail


def _error(status: int, error: str, detail: str) -> JsonResponse:
    return JsonResponse({"error": error, "detail": detail}, status=status)


def _api(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            return view_func(request, *args, **kwargs)
        except ApiError as exc:
            return _error(exc.status, exc.error, exc.detail)
        except ServiceError as exc:
            return _error(exc.status, exc.error, exc.detail)

    return wrapper


def _body(request):
    raw = request.body or b"{}"
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        raise ApiError(422, "VALIDATION", "请求体不是合法 JSON")
    if not isinstance(data, dict):
        raise ApiError(422, "VALIDATION", "请求体必须是 JSON 对象")
    return data


def _int(value, field, required=True, default=None, positive=False):
    if value is None:
        if required:
            raise ApiError(422, "VALIDATION", f"{field} 必填")
        return default
    if isinstance(value, bool):
        raise ApiError(422, "VALIDATION", f"{field} 必须是整数")
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ApiError(422, "VALIDATION", f"{field} 必须是整数")
    if positive and value <= 0:
        raise ApiError(422, "VALIDATION", f"{field} 必须为正整数")
    return value


def _date(value, field, required=True):
    if value in (None, ""):
        if required:
            raise ApiError(422, "VALIDATION", f"{field} 必填")
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        raise ApiError(422, "VALIDATION", f"{field} 必须是 YYYY-MM-DD")


def _text(data, field, required=True, default="", max_length=None):
    value = data.get(field)
    if value is None:
        if required:
            raise ApiError(422, "VALIDATION", f"{field} 必填")
        return default
    if not isinstance(value, str):
        raise ApiError(422, "VALIDATION", f"{field} 必须是字符串")
    value = value.strip()
    if required and not value:
        raise ApiError(422, "VALIDATION", f"{field} 不能为空")
    if max_length and len(value) > max_length:
        raise ApiError(422, "VALIDATION", f"{field} 超过 {max_length} 字符")
    return value


def _auth(request):
    raw = request.headers.get("X-User-Id")
    if not raw:
        raise ApiError(401, "UNAUTHORIZED", "缺少 X-User-Id")
    try:
        user_id = int(raw)
    except ValueError:
        raise ApiError(401, "UNAUTHORIZED", "X-User-Id 非法")
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        raise ApiError(401, "UNAUTHORIZED", "未知用户")
    return user


def supplier_json(s: Supplier) -> dict:
    return {
        "id": s.id,
        "name": s.name,
        "license_no": s.license_no,
        "legal_rep": s.legal_rep,
        "address": s.address,
        "contact": s.contact,
        "status": s.status,
        "first_deal_status": s.first_deal_status,
        "frozen": s.frozen,
        "frozen_reason": s.frozen_reason,
        "version": s.version,
        "created_at": s.created_at.isoformat(),
    }


def product_json(p: Product) -> dict:
    return {
        "id": p.id,
        "supplier_id": p.supplier_id,
        "name": p.name,
        "approval_no": p.approval_no,
        "specification": p.specification,
        "status": p.status,
        "first_deal_status": p.first_deal_status,
        "frozen": p.frozen,
        "frozen_reason": p.frozen_reason,
        "version": p.version,
        "created_at": p.created_at.isoformat(),
    }


def certificate_json(c: Certificate) -> dict:
    days = (c.expires_at - clock.today()).days
    return {
        "id": c.id,
        "owner_type": c.owner_type,
        "owner_id": c.owner_id,
        "cert_type": c.cert_type,
        "certificate_no": c.certificate_no,
        "issued_at": c.issued_at.isoformat(),
        "expires_at": c.expires_at.isoformat(),
        "valid_months": c.valid_months,
        "status": c.status,
        "version": c.version,
        "replaced_by": c.replaced_by,
        "days_remaining": days,
        "expired": days < 0,
        "created_at": c.created_at.isoformat(),
    }


def first_deal_json(a: FirstDeal) -> dict:
    return {
        "id": a.id,
        "target_type": a.target_type,
        "target_id": a.target_id,
        "status": a.status,
        "initiated_by": a.initiated_by_id,
        "note": a.note,
        "decision_reason": a.decision_reason,
        "decided_by": a.decided_by_id,
        "created_at": a.created_at.isoformat(),
        "decided_at": a.decided_at.isoformat() if a.decided_at else None,
    }


def change_request_json(r: ChangeRequest) -> dict:
    return {
        "id": r.id,
        "target_type": r.target_type,
        "target_id": r.target_id,
        "status": r.status,
        "changes": r.changes,
        "reason": r.reason,
        "decision_reason": r.decision_reason,
        "requested_by": r.requested_by_id,
        "decided_by": r.decided_by_id,
        "created_at": r.created_at.isoformat(),
        "decided_at": r.decided_at.isoformat() if r.decided_at else None,
        "applied_version": r.applied_version,
    }


def archive_json(a: ArchiveVersion) -> dict:
    return {
        "id": a.id,
        "target_type": a.target_type,
        "target_id": a.target_id,
        "version": a.version,
        "data": a.data,
        "status": a.status,
        "created_by": a.created_by_id,
        "created_at": a.created_at.isoformat(),
    }


def alert_json(a: ExpiryAlert) -> dict:
    cert = a.certificate
    return {
        "id": a.id,
        "certificate_id": cert.id,
        "level": a.level,
        "expires_at": a.expires_at.isoformat(),
        "owner_type": cert.owner_type,
        "owner_id": cert.owner_id,
        "cert_type": cert.cert_type,
        "certificate_no": cert.certificate_no,
        "created_at": a.created_at.isoformat(),
    }


def audit_json(a: AuditLog) -> dict:
    return {
        "id": a.id,
        "actor_id": a.actor_id,
        "action": a.action,
        "object_type": a.object_type,
        "object_id": a.object_id,
        "before": a.before,
        "after": a.after,
        "created_at": a.created_at.isoformat(),
    }


def purchase_order_json(o: PurchaseOrder) -> dict:
    return {
        "id": o.id,
        "supplier_id": o.supplier_id,
        "product_id": o.product_id,
        "quantity": o.quantity,
        "unit_price": o.unit_price,
        "supplier_version": o.supplier_version,
        "product_version": o.product_version,
        "status": o.status,
        # 规避实现：实时从当前供应商/品种档案拼展示，不读历史快照。
        "snapshot": services.build_snapshot(o.supplier, o.product, clock.today()),
        "created_by": o.created_by_id,
        "created_at": o.created_at.isoformat(),
    }


def inbound_json(i: InboundOrder) -> dict:
    return {
        "id": i.id,
        "supplier_id": i.supplier_id,
        "product_id": i.product_id,
        "quantity": i.quantity,
        "created_by": i.created_by_id,
        "created_at": i.created_at.isoformat(),
    }


@csrf_exempt
def health(request):
    return JsonResponse({"ok": True, "now": clock.iso()})


@csrf_exempt
@_api
def suppliers(request):
    user = _auth(request)
    if request.method == "GET":
        qs = Supplier.objects.all()
        status = request.GET.get("status")
        if status:
            qs = qs.filter(status=status)
        q = request.GET.get("q")
        if q:
            qs = qs.filter(name__icontains=q)
        return JsonResponse({"items": [supplier_json(s) for s in qs]})
    if request.method == "POST":
        data = _body(request)
        supplier = Supplier.objects.create(
            name=_text(data, "name", max_length=200),
            license_no=_text(data, "license_no", max_length=80),
            legal_rep=_text(data, "legal_rep", required=False, max_length=80),
            address=_text(data, "address", required=False, max_length=300),
            contact=_text(data, "contact", required=False, max_length=80),
        )
        services.initialize_archive(
            "supplier", supplier.id, services.supplier_data(supplier), user, "supplier.create"
        )
        return JsonResponse(supplier_json(supplier), status=201)
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")


@csrf_exempt
@_api
def supplier_detail(request, pk):
    _auth(request)
    supplier = Supplier.objects.filter(pk=pk).first()
    if supplier is None:
        return _error(404, "NOT_FOUND", "供应商不存在")
    if request.method == "GET":
        return JsonResponse(supplier_json(supplier))
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")


@csrf_exempt
@_api
def products(request):
    user = _auth(request)
    if request.method == "GET":
        qs = Product.objects.all()
        supplier_id = request.GET.get("supplier_id")
        if supplier_id:
            qs = qs.filter(supplier_id=_int(supplier_id, "supplier_id"))
        return JsonResponse({"items": [product_json(p) for p in qs]})
    if request.method == "POST":
        data = _body(request)
        supplier_id = _int(data.get("supplier_id"), "supplier_id")
        supplier = Supplier.objects.filter(pk=supplier_id).first()
        if supplier is None:
            return _error(404, "NOT_FOUND", "供应商不存在")
        product = Product.objects.create(
            supplier=supplier,
            name=_text(data, "name", max_length=200),
            approval_no=_text(data, "approval_no", max_length=80),
            specification=_text(data, "specification", required=False, max_length=200),
        )
        services.initialize_archive(
            "product", product.id, services.product_data(product), user, "product.create"
        )
        return JsonResponse(product_json(product), status=201)
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")


@csrf_exempt
@_api
def product_detail(request, pk):
    _auth(request)
    product = Product.objects.filter(pk=pk).first()
    if product is None:
        return _error(404, "NOT_FOUND", "品种不存在")
    if request.method == "GET":
        return JsonResponse(product_json(product))
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")


def _owner_exists(owner_type, owner_id):
    if owner_type == "supplier":
        return Supplier.objects.filter(pk=owner_id).exists()
    if owner_type == "product":
        return Product.objects.filter(pk=owner_id).exists()
    return False


@csrf_exempt
@_api
def certificates(request):
    user = _auth(request)
    if request.method == "GET":
        qs = Certificate.objects.all()
        if request.GET.get("include_archived") not in ("1", "true", "yes"):
            qs = qs.filter(status="valid")
        owner_type = request.GET.get("owner_type")
        if owner_type:
            qs = qs.filter(owner_type=owner_type)
        owner_id = request.GET.get("owner_id")
        if owner_id:
            qs = qs.filter(owner_id=_int(owner_id, "owner_id"))
        certificate_id = request.GET.get("certificate_id")
        if certificate_id:
            qs = qs.filter(pk=_int(certificate_id, "certificate_id"))
        return JsonResponse({"items": [certificate_json(c) for c in qs]})
    if request.method == "POST":
        data = _body(request)
        owner_type = _text(data, "owner_type", max_length=20)
        if owner_type not in ("supplier", "product"):
            raise ApiError(422, "VALIDATION", "owner_type 只能是 supplier 或 product")
        owner_id = _int(data.get("owner_id"), "owner_id")
        if not _owner_exists(owner_type, owner_id):
            return _error(404, "NOT_FOUND", "证照归属对象不存在")
        cert_type = _text(data, "cert_type", max_length=80)
        certificate_no = _text(data, "certificate_no", max_length=120)
        issued_at = _date(data.get("issued_at"), "issued_at")
        valid_months = None
        expires_raw = data.get("expires_at")
        if expires_raw in (None, ""):
            valid_months = _int(data.get("valid_months"), "valid_months", positive=True)
            expires_at = compute_expiry(issued_at, valid_months)
        else:
            expires_at = _date(expires_raw, "expires_at")
            if data.get("valid_months") is not None:
                valid_months = _int(data.get("valid_months"), "valid_months", positive=True)
        if expires_at < issued_at:
            raise ApiError(422, "VALIDATION", "expires_at 不能早于 issued_at")
        cert = services.register_certificate(
            user, owner_type, owner_id, cert_type, certificate_no, issued_at, expires_at,
            valid_months=valid_months,
        )
        return JsonResponse(certificate_json(cert), status=201)
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")


@csrf_exempt
@_api
def certificate_detail(request, pk):
    _auth(request)
    cert = Certificate.objects.filter(pk=pk).first()
    if cert is None:
        return _error(404, "NOT_FOUND", "证照不存在")
    if request.method == "GET":
        return JsonResponse(certificate_json(cert))
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")


@csrf_exempt
@_api
def first_deals(request):
    user = _auth(request)
    if request.method == "GET":
        qs = FirstDeal.objects.all()
        target_type = request.GET.get("target_type")
        if target_type:
            qs = qs.filter(target_type=target_type)
        target_id = request.GET.get("target_id")
        if target_id:
            qs = qs.filter(target_id=_int(target_id, "target_id"))
        status = request.GET.get("status")
        if status:
            qs = qs.filter(status=status)
        return JsonResponse({"items": [first_deal_json(a) for a in qs]})
    if request.method == "POST":
        if user.role not in ("purchaser", "quality"):
            raise ApiError(403, "FORBIDDEN", "当前角色不能发起首营申请")
        data = _body(request)
        target_type = _text(data, "target_type", max_length=20)
        target_id = _int(data.get("target_id"), "target_id")
        note = _text(data, "note", required=False, default="", max_length=2000)
        application = services.initiate_first_deal(user, target_type, target_id, note=note)
        return JsonResponse(first_deal_json(application), status=201)
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")


@csrf_exempt
@_api
def first_deal_approve(request, pk):
    user = _auth(request)
    if request.method != "POST":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 POST")
    application = services.approve_first_deal(user, pk)
    return JsonResponse(first_deal_json(application))


@csrf_exempt
@_api
def first_deal_reject(request, pk):
    user = _auth(request)
    if request.method != "POST":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 POST")
    data = _body(request)
    reason = _text(data, "reason", required=False, default="", max_length=2000)
    application = services.reject_first_deal(user, pk, reason=reason)
    return JsonResponse(first_deal_json(application))


@csrf_exempt
@_api
def first_deal_resubmit(request, pk):
    user = _auth(request)
    if request.method != "POST":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 POST")
    data = _body(request)
    note = None
    if "note" in data:
        note = _text(data, "note", required=False, default="", max_length=2000)
    application = services.resubmit_first_deal(user, pk, note=note)
    return JsonResponse(first_deal_json(application))


@csrf_exempt
@_api
def expiry_scan(request):
    user = _auth(request)
    if request.method != "POST":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 POST")
    return JsonResponse(services.expiry_scan(user))


@csrf_exempt
@_api
def change_requests(request):
    user = _auth(request)
    if request.method == "GET":
        qs = ChangeRequest.objects.all()
        target_type = request.GET.get("target_type")
        if target_type:
            qs = qs.filter(target_type=target_type)
        target_id = request.GET.get("target_id")
        if target_id:
            qs = qs.filter(target_id=_int(target_id, "target_id"))
        status = request.GET.get("status")
        if status:
            qs = qs.filter(status=status)
        return JsonResponse({"items": [change_request_json(r) for r in qs]})
    if request.method == "POST":
        if user.role not in ("purchaser", "quality"):
            raise ApiError(403, "FORBIDDEN", "当前角色不能发起变更申请")
        data = _body(request)
        target_type = _text(data, "target_type", max_length=20)
        target_id = _int(data.get("target_id"), "target_id")
        changes = data.get("changes")
        reason = _text(data, "reason", required=False, default="", max_length=2000)
        request_obj = services.create_change_request(
            user, target_type, target_id, changes, reason=reason
        )
        return JsonResponse(change_request_json(request_obj), status=201)
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")


@csrf_exempt
@_api
def change_request_approve(request, pk):
    user = _auth(request)
    if request.method != "POST":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 POST")
    request_obj = services.approve_change_request(user, pk)
    return JsonResponse(change_request_json(request_obj))


@csrf_exempt
@_api
def change_request_reject(request, pk):
    user = _auth(request)
    if request.method != "POST":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 POST")
    data = _body(request)
    reason = _text(data, "reason", required=False, default="", max_length=2000)
    request_obj = services.reject_change_request(user, pk, reason=reason)
    return JsonResponse(change_request_json(request_obj))


@csrf_exempt
@_api
def archives(request):
    _auth(request)
    if request.method != "GET":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")
    qs = ArchiveVersion.objects.all()
    target_type = request.GET.get("target_type")
    if target_type:
        qs = qs.filter(target_type=target_type)
    target_id = request.GET.get("target_id")
    if target_id:
        qs = qs.filter(target_id=_int(target_id, "target_id"))
    return JsonResponse({"items": [archive_json(a) for a in qs]})


@csrf_exempt
@_api
def archive_restore(request):
    user = _auth(request)
    if request.method != "POST":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 POST")
    data = _body(request)
    target_type = _text(data, "target_type", max_length=20)
    target_id = _int(data.get("target_id"), "target_id")
    version = _int(data.get("version"), "version", positive=True)
    return JsonResponse(services.restore_archive(user, target_type, target_id, version))


@csrf_exempt
@_api
def purchase_orders(request):
    user = _auth(request)
    if request.method == "GET":
        return JsonResponse(
            {"items": [purchase_order_json(o) for o in PurchaseOrder.objects.all()]}
        )
    if request.method == "POST":
        data = _body(request)
        supplier_id = _int(data.get("supplier_id"), "supplier_id")
        product_id = _int(data.get("product_id"), "product_id")
        quantity = _int(data.get("quantity"), "quantity", positive=True)
        unit_price = _int(data.get("unit_price"), "unit_price", positive=True)
        order = services.create_purchase_order(
            user, supplier_id, product_id, quantity, unit_price
        )
        return JsonResponse(purchase_order_json(order), status=201)
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")


@csrf_exempt
@_api
def purchase_order_detail(request, pk):
    _auth(request)
    order = PurchaseOrder.objects.filter(pk=pk).first()
    if order is None:
        return _error(404, "NOT_FOUND", "采购单不存在")
    if request.method == "GET":
        return JsonResponse(purchase_order_json(order))
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")


@csrf_exempt
@_api
def inbounds(request):
    user = _auth(request)
    if request.method == "GET":
        return JsonResponse(
            {"items": [inbound_json(i) for i in InboundOrder.objects.all()]}
        )
    if request.method == "POST":
        data = _body(request)
        supplier_id = _int(data.get("supplier_id"), "supplier_id")
        product_id = _int(data.get("product_id"), "product_id")
        quantity = _int(data.get("quantity"), "quantity", positive=True)
        inbound = services.create_inbound(user, supplier_id, product_id, quantity)
        return JsonResponse(inbound_json(inbound), status=201)
    return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")


@csrf_exempt
@_api
def alerts(request):
    _auth(request)
    if request.method != "GET":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")
    qs = ExpiryAlert.objects.select_related("certificate").all()
    level = request.GET.get("level")
    if level:
        qs = qs.filter(level=level)
    owner_type = request.GET.get("owner_type")
    if owner_type:
        qs = qs.filter(certificate__owner_type=owner_type)
    owner_id = request.GET.get("owner_id")
    if owner_id:
        qs = qs.filter(certificate__owner_id=_int(owner_id, "owner_id"))
    certificate_id = request.GET.get("certificate_id")
    if certificate_id:
        qs = qs.filter(certificate_id=_int(certificate_id, "certificate_id"))
    return JsonResponse({"items": [alert_json(a) for a in qs]})


@csrf_exempt
@_api
def audits(request):
    _auth(request)
    if request.method != "GET":
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")
    qs = AuditLog.objects.all()
    object_type = request.GET.get("object_type")
    if object_type:
        qs = qs.filter(object_type=object_type)
    object_id = request.GET.get("object_id")
    if object_id:
        qs = qs.filter(object_id=_int(object_id, "object_id"))
    action = request.GET.get("action")
    if action:
        qs = qs.filter(action=action)
    return JsonResponse({"items": [audit_json(a) for a in qs]})


def not_found(request, exception=None):
    return _error(404, "NOT_FOUND", "接口不存在")
