"""gspkit v1 数据模型：人员、供应商、品种、证照（仅建档与效期）。"""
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
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gsp_certificate"
        ordering = ["id"]
