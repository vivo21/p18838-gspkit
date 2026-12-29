"""gspkit v1 HTTP JSON API：供应商/品种建档、证照上传与到期日、列表筛选。"""
import json
from datetime import date, datetime

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from . import clock
from .models import Certificate, Product, Supplier, User
from .services import compute_expiry


class ApiError(Exception):
    def __init__(self, status: int, error: str, detail: str):
        super().__init__(detail)
        self.status = status
        self.error = error
        self.detail = detail


def _error(status: int, error: str, detail: str) -> JsonResponse:
    return JsonResponse({"error": error, "detail": detail}, status=status)


def _body(request):
    raw = request.body or b"{}"
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        raise ApiError(422, "VALIDATION", "请求体不是合法 JSON")
    if not isinstance(data, dict):
        raise ApiError(422, "VALIDATION", "请求体必须是 JSON 对象")
    return data


def _int(value, field, required=True, default=None):
    if value is None:
        if required:
            raise ApiError(422, "VALIDATION", f"{field} 必填")
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ApiError(422, "VALIDATION", f"{field} 必须是整数")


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
        "days_remaining": days,
        "expired": days < 0,
        "created_at": c.created_at.isoformat(),
    }


@csrf_exempt
def health(request):
    return JsonResponse({"ok": True, "now": clock.iso()})


@csrf_exempt
def suppliers(request):
    try:
        if request.method == "GET":
            _auth(request)
            qs = Supplier.objects.all()
            status = request.GET.get("status")
            if status:
                qs = qs.filter(status=status)
            q = request.GET.get("q")
            if q:
                qs = qs.filter(name__icontains=q)
            return JsonResponse({"items": [supplier_json(s) for s in qs]})
        if request.method == "POST":
            _auth(request)
            data = _body(request)
            s = Supplier.objects.create(
                name=_text(data, "name", max_length=200),
                license_no=_text(data, "license_no", max_length=80),
                legal_rep=_text(data, "legal_rep", required=False, max_length=80),
                address=_text(data, "address", required=False, max_length=300),
                contact=_text(data, "contact", required=False, max_length=80),
            )
            return JsonResponse(supplier_json(s), status=201)
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")
    except ApiError as exc:
        return _error(exc.status, exc.error, exc.detail)


@csrf_exempt
def supplier_detail(request, pk):
    try:
        _auth(request)
        s = Supplier.objects.filter(pk=pk).first()
        if s is None:
            return _error(404, "NOT_FOUND", "供应商不存在")
        if request.method == "GET":
            return JsonResponse(supplier_json(s))
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")
    except ApiError as exc:
        return _error(exc.status, exc.error, exc.detail)


@csrf_exempt
def products(request):
    try:
        if request.method == "GET":
            _auth(request)
            qs = Product.objects.all()
            supplier_id = request.GET.get("supplier_id")
            if supplier_id:
                qs = qs.filter(supplier_id=_int(supplier_id, "supplier_id"))
            return JsonResponse({"items": [product_json(p) for p in qs]})
        if request.method == "POST":
            _auth(request)
            data = _body(request)
            supplier_id = _int(data.get("supplier_id"), "supplier_id")
            supplier = Supplier.objects.filter(pk=supplier_id).first()
            if supplier is None:
                return _error(404, "NOT_FOUND", "供应商不存在")
            p = Product.objects.create(
                supplier=supplier,
                name=_text(data, "name", max_length=200),
                approval_no=_text(data, "approval_no", max_length=80),
                specification=_text(data, "specification", required=False, max_length=200),
            )
            return JsonResponse(product_json(p), status=201)
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")
    except ApiError as exc:
        return _error(exc.status, exc.error, exc.detail)


@csrf_exempt
def product_detail(request, pk):
    try:
        _auth(request)
        p = Product.objects.filter(pk=pk).first()
        if p is None:
            return _error(404, "NOT_FOUND", "品种不存在")
        if request.method == "GET":
            return JsonResponse(product_json(p))
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")
    except ApiError as exc:
        return _error(exc.status, exc.error, exc.detail)


def _owner_exists(owner_type, owner_id):
    if owner_type == "supplier":
        return Supplier.objects.filter(pk=owner_id).exists()
    if owner_type == "product":
        return Product.objects.filter(pk=owner_id).exists()
    return False


@csrf_exempt
def certificates(request):
    try:
        if request.method == "GET":
            _auth(request)
            qs = Certificate.objects.all()
            owner_type = request.GET.get("owner_type")
            if owner_type:
                qs = qs.filter(owner_type=owner_type)
            owner_id = request.GET.get("owner_id")
            if owner_id:
                qs = qs.filter(owner_id=_int(owner_id, "owner_id"))
            return JsonResponse({"items": [certificate_json(c) for c in qs]})
        if request.method == "POST":
            _auth(request)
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
                valid_months = _int(data.get("valid_months"), "valid_months")
                if valid_months <= 0:
                    raise ApiError(422, "VALIDATION", "valid_months 必须为正整数")
                expires_at = compute_expiry(issued_at, valid_months)
            else:
                expires_at = _date(expires_raw, "expires_at")
                if data.get("valid_months") is not None:
                    valid_months = _int(data.get("valid_months"), "valid_months")
            if expires_at < issued_at:
                raise ApiError(422, "VALIDATION", "expires_at 不能早于 issued_at")
            c = Certificate.objects.create(
                owner_type=owner_type,
                owner_id=owner_id,
                cert_type=cert_type,
                certificate_no=certificate_no,
                issued_at=issued_at,
                expires_at=expires_at,
                valid_months=valid_months,
            )
            return JsonResponse(certificate_json(c), status=201)
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET/POST")
    except ApiError as exc:
        return _error(exc.status, exc.error, exc.detail)


@csrf_exempt
def certificate_detail(request, pk):
    try:
        _auth(request)
        c = Certificate.objects.filter(pk=pk).first()
        if c is None:
            return _error(404, "NOT_FOUND", "证照不存在")
        if request.method == "GET":
            return JsonResponse(certificate_json(c))
        return _error(405, "METHOD_NOT_ALLOWED", "仅支持 GET")
    except ApiError as exc:
        return _error(exc.status, exc.error, exc.detail)


def not_found(request, exception=None):
    return _error(404, "NOT_FOUND", "接口不存在")
