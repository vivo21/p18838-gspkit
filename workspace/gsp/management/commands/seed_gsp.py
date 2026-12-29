"""种子命令：固定 SEED=20261227，全合成供应商/品种/证照/人员（无真实企业数据）。"""
import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction

from gsp import clock
from gsp.models import Certificate, Product, Supplier, User

SEED = 20261227
SURNAMES = ["赵", "钱", "孙", "李", "周", "吴", "郑", "王", "冯", "陈"]
REGIONS = ["安和", "清河", "明远", "康泰", "仁和", "益民", "同德", "济世", "宏济", "泰然"]
DRUG_WORDS = ["阿莫西林", "布洛芬", "板蓝根", "维生素C", "蒙脱石散", "氯雷他定", "阿奇霉素", "奥美拉唑"]
CERT_TYPES = ["营业执照", "药品经营许可证", "医疗器械经营许可证"]
CERT_NAMES = ["供应商", "品种"]


class Command(BaseCommand):
    help = "生成合成 GSP 演示数据（默认 60 供应商/300 品种/800 证照/4 人员；幂等）"

    def add_arguments(self, parser):
        parser.add_argument("--suppliers", type=int, default=60)
        parser.add_argument("--products-per-supplier", type=int, default=5)
        parser.add_argument("--certs-per-supplier", type=int, default=10)

    def handle(self, *args, **options):
        rng = random.Random(SEED)
        today = clock.today()
        with transaction.atomic():
            for role, name in [
                ("purchaser", "合成采购员甲"),
                ("purchaser", "合成采购员乙"),
                ("quality", "合成质量负责人丙"),
                ("quality", "合成质量负责人丁"),
            ]:
                if not User.objects.filter(name=name, role=role).exists():
                    User.objects.create(name=name, role=role)
            created_s = created_p = created_c = 0
            for i in range(options["suppliers"]):
                name = f"{REGIONS[i % 10]}{rng.choice(DRUG_WORDS)}医药有限公司{i + 1:03d}"
                license_no = f"合成-SUP-{SEED % 100000}-{i + 1:04d}"
                if not Supplier.objects.filter(name=name).exists():
                    s = Supplier.objects.create(
                        name=name,
                        license_no=license_no,
                        legal_rep=f"{rng.choice(SURNAMES)}合成{i + 1:02d}",
                        address=f"合成省{rng.choice(REGIONS)}市示例路{i + 1}号",
                        contact=f"联系人{i + 1:03d}",
                    )
                    created_s += 1
                    for j in range(options["products_per_supplier"]):
                        pname = f"{rng.choice(DRUG_WORDS)}{i % 7 + 1}片{j + 1:02d}"
                        if not Product.objects.filter(supplier=s, name=pname).exists():
                            Product.objects.create(
                                supplier=s,
                                name=pname,
                                approval_no=f"合成-国药准字-{SEED % 10000}-{i + 1:04d}{j + 1:02d}",
                                specification=f"{rng.choice([10, 20, 50, 100])}mg×{rng.choice([12, 24, 36])}片",
                            )
                            created_p += 1
                    for k in range(options["certs_per_supplier"]):
                        cert_type = CERT_TYPES[k % len(CERT_TYPES)]
                        cert_no = f"合成-CERT-{SEED % 10000}-{i + 1:04d}-{k + 1:02d}"
                        if not Certificate.objects.filter(certificate_no=cert_no).exists():
                            issued = today - timedelta(days=rng.randint(10, 800))
                            expires = issued + timedelta(days=rng.randint(60, 1200))
                            Certificate.objects.create(
                                owner_type="supplier",
                                owner_id=s.id,
                                cert_type=cert_type,
                                certificate_no=cert_no,
                                issued_at=issued,
                                expires_at=expires,
                            )
                            created_c += 1
            self.stdout.write(
                f"seed_gsp: users={User.objects.count()} suppliers_new={created_s} "
                f"products_new={created_p} certificates_new={created_c} seed={SEED}"
            )
