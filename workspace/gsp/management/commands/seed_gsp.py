"""种子命令：固定 SEED=20261227，全合成 60 供应商 / 300 品种 / 800 证照（幂等）。"""
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction

from gsp import clock
from gsp.models import Certificate, Product, Supplier, User

SEED = 20261227
REGIONS = ["安和", "清河", "明远", "康泰", "仁和", "益民", "同德", "济世", "宏济", "泰然"]
DRUG_WORDS = ["阿莫西林", "布洛芬", "板蓝根", "维生素C", "蒙脱石散", "氯雷他定", "阿奇霉素", "奥美拉唑"]
CERT_TYPES = [
    "营业执照",
    "药品经营许可证",
    "医疗器械经营许可证",
    "食品经营许可证",
    "第二类医疗器械经营备案凭证",
]
BASE_ISSUE = date(2025, 1, 1)


def seed_people():
    users = {}
    for role, name in [
        ("purchaser", "合成采购员甲"),
        ("purchaser", "合成采购员乙"),
        ("quality", "合成质量负责人丙"),
        ("quality", "合成质量负责人丁"),
    ]:
        user, _ = User.objects.get_or_create(name=name, role=role)
        users[name] = user
    return users


class Command(BaseCommand):
    help = "生成合成 GSP 演示数据：60 供应商 / 300 品种 / 800 证照 / 4 人员（幂等）"

    def add_arguments(self, parser):
        parser.add_argument("--suppliers", type=int, default=60)
        parser.add_argument("--products-per-supplier", type=int, default=5)
        parser.add_argument("--supplier-certs-per-supplier", type=int, default=10)
        parser.add_argument("--product-certs", type=int, default=200)

    def handle(self, *args, **options):
        with transaction.atomic():
            seed_people()
            suppliers = []
            for i in range(options["suppliers"]):
                supplier, _ = Supplier.objects.get_or_create(
                    license_no=f"SYN-GSP-S-{i + 1:04d}",
                    defaults={
                        "name": f"{REGIONS[i % 10]}合成医药有限公司{i + 1:03d}",
                        "legal_rep": f"合成法人{i + 1:03d}",
                        "address": f"合成省{REGIONS[i % 10]}市示例路{i + 1}号",
                        "contact": f"合成联系人{i + 1:03d}",
                    },
                )
                suppliers.append(supplier)

            products = []
            for i, supplier in enumerate(suppliers):
                for j in range(options["products_per_supplier"]):
                    product, _ = Product.objects.get_or_create(
                        approval_no=f"SYN-GSP-AP-{i + 1:04d}-{j + 1:02d}",
                        defaults={
                            "supplier": supplier,
                            "name": f"合成品种{i + 1:03d}-{j + 1:02d}",
                            "specification": f"{10 * (j + 1)}mg×12片",
                        },
                    )
                    products.append(product)

            for i, supplier in enumerate(suppliers):
                for k in range(options["supplier_certs_per_supplier"]):
                    issued = BASE_ISSUE + timedelta(days=(i * 37 + k * 11) % 420)
                    Certificate.objects.get_or_create(
                        certificate_no=f"SYN-GSP-CERT-S-{i + 1:04d}-{k + 1:02d}",
                        defaults={
                            "owner_type": "supplier",
                            "owner_id": supplier.id,
                            "cert_type": CERT_TYPES[k % len(CERT_TYPES)],
                            "issued_at": issued,
                            "expires_at": issued + timedelta(days=365),
                        },
                    )

            for idx, product in enumerate(products[: options["product_certs"]]):
                issued = BASE_ISSUE + timedelta(days=(idx * 23 + 17) % 420)
                Certificate.objects.get_or_create(
                    certificate_no=f"SYN-GSP-CERT-P-{idx + 1:04d}-01",
                    defaults={
                        "owner_type": "product",
                        "owner_id": product.id,
                        "cert_type": "药品注册证",
                        "issued_at": issued,
                        "expires_at": issued + timedelta(days=365),
                    },
                )

        self.stdout.write(
            "seed_gsp: users=%d suppliers=%d products=%d certificates=%d seed=%d today=%s"
            % (
                User.objects.count(),
                Supplier.objects.count(),
                Product.objects.count(),
                Certificate.objects.count(),
                SEED,
                clock.today().isoformat(),
            )
        )
