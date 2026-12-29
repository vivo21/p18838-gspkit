"""gspkit v2 数据模型：首营审批、冻结、版本档案、采购快照与审计。"""
from django.db import models


class User(models.Model):
    ROLE_PURCHASER = "purchaser"
    ROLE_QUALITY = "quality"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = [
        (ROLE_PURCHASER, "采购员"),
        (ROLE_QUALITY, "质量负责人"),
        (ROLE_ADMIN, "管理员"),
    ]

    name = models.CharField(max_length=100)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    class Meta:
        db_table = "gsp_user"
        ordering = ["id"]


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    license_no = models.CharField(max_length=80)
    legal_rep = models.CharField(max_length=80, blank=True, default="")
    address = models.CharField(max_length=300, blank=True, default="")
    contact = models.CharField(max_length=80, blank=True, default="")
    status = models.CharField(max_length=20, default="active")
    first_deal_status = models.CharField(max_length=20, default="none")
    frozen = models.BooleanField(default=False)
    frozen_reason = models.CharField(max_length=120, blank=True, default="")
    version = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_supplier"
        ordering = ["id"]


class Product(models.Model):
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="products"
    )
    name = models.CharField(max_length=200)
    approval_no = models.CharField(max_length=80)
    specification = models.CharField(max_length=200, blank=True, default="")
    status = models.CharField(max_length=20, default="active")
    first_deal_status = models.CharField(max_length=20, default="none")
    frozen = models.BooleanField(default=False)
    frozen_reason = models.CharField(max_length=120, blank=True, default="")
    version = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_product"
        ordering = ["id"]


class Certificate(models.Model):
    owner_type = models.CharField(max_length=20)
    owner_id = models.IntegerField()
    cert_type = models.CharField(max_length=80)
    certificate_no = models.CharField(max_length=120)
    issued_at = models.DateField()
    expires_at = models.DateField()
    valid_months = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, default="valid")
    version = models.IntegerField(default=1)
    replaced_by = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_certificate"
        ordering = ["id"]


class FirstDeal(models.Model):
    target_type = models.CharField(max_length=20)
    target_id = models.IntegerField()
    initiated_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="first_deals_initiated"
    )
    status = models.CharField(max_length=20, default="pending")
    note = models.TextField(blank=True, default="")
    decision_reason = models.TextField(blank=True, default="")
    decided_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="first_deals_decided"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "gsp_firstdeal"
        ordering = ["id"]


class ChangeRequest(models.Model):
    target_type = models.CharField(max_length=20)
    target_id = models.IntegerField()
    requested_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="change_requests"
    )
    changes = models.JSONField(default=dict)
    reason = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, default="pending")
    decision_reason = models.TextField(blank=True, default="")
    decided_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="change_requests_decided"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    applied_version = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "gsp_changerequest"
        ordering = ["id"]


class ArchiveVersion(models.Model):
    target_type = models.CharField(max_length=20)
    target_id = models.IntegerField()
    version = models.IntegerField()
    data = models.JSONField(default=dict)
    status = models.CharField(max_length=20, default="active")
    created_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="archive_versions"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_archiveversion"
        ordering = ["target_type", "target_id", "version"]
        unique_together = [("target_type", "target_id", "version")]


class PurchaseOrder(models.Model):
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="purchase_orders"
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="purchase_orders"
    )
    quantity = models.IntegerField()
    unit_price = models.IntegerField()
    supplier_version = models.IntegerField()
    product_version = models.IntegerField()
    snapshot = models.JSONField(default=dict)
    status = models.CharField(max_length=20, default="created")
    created_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="purchase_orders"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_purchaseorder"
        ordering = ["id"]


class InboundOrder(models.Model):
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="inbound_orders"
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="inbound_orders"
    )
    quantity = models.IntegerField()
    created_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="inbound_orders"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_inboundorder"
        ordering = ["id"]


class ExpiryAlert(models.Model):
    certificate = models.ForeignKey(
        Certificate, on_delete=models.PROTECT, related_name="alerts"
    )
    level = models.CharField(max_length=20)
    expires_at = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_expiryalert"
        ordering = ["id"]
        unique_together = [("certificate", "level", "expires_at")]


class AuditLog(models.Model):
    actor = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_logs"
    )
    action = models.CharField(max_length=80)
    object_type = models.CharField(max_length=40)
    object_id = models.IntegerField()
    before = models.JSONField(default=dict)
    after = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_auditlog"
        ordering = ["id"]
