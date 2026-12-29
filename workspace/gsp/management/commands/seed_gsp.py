"""种子命令：固定 SEED=20261227，全合成 60 供应商 / 300 品种 / 800 证照；参考解另含 500 条审批 / 300 张采购单（幂等）。"""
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
    help = "生成合成 GSP 演示数据：60 供应商 / 300 品种 / 800 证照 / 500 审批 / 300 采购单（幂等）"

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

            try:
                from gsp import services
                from gsp.models import ArchiveVersion, ChangeRequest, FirstDeal, PurchaseOrder
            except ImportError:
                pass
            else:
                if hasattr(Supplier, "first_deal_status"):
                    purchaser = User.objects.filter(role="purchaser").order_by("id").first()
                    quality = User.objects.filter(role="quality").order_by("id").first()
                    for s in suppliers:
                        if not ArchiveVersion.objects.filter(
                            target_type="supplier", target_id=s.id
                        ).exists():
                            ArchiveVersion.objects.create(
                                target_type="supplier", target_id=s.id, version=1,
                                data=services.supplier_data(s), status="active",
                                created_by=purchaser,
                            )
                    for p in products:
                        if not ArchiveVersion.objects.filter(
                            target_type="product", target_id=p.id
                        ).exists():
                            ArchiveVersion.objects.create(
                                target_type="product", target_id=p.id, version=1,
                                data=services.product_data(p), status="active",
                                created_by=purchaser,
                            )
                    for s in suppliers:
                        if not FirstDeal.objects.filter(
                            target_type="supplier", target_id=s.id
                        ).exists():
                            FirstDeal.objects.create(
                                target_type="supplier", target_id=s.id,
                                initiated_by=purchaser, status="approved",
                                note="演示首营审批", decided_by=quality,
                            )
                        s.first_deal_status = "approved"
                        s.save(update_fields=["first_deal_status"])
                    for p in products:
                        if not FirstDeal.objects.filter(
                            target_type="product", target_id=p.id
                        ).exists():
                            FirstDeal.objects.create(
                                target_type="product", target_id=p.id,
                                initiated_by=purchaser, status="approved",
                                note="演示品种首营审批", decided_by=quality,
                            )
                        p.first_deal_status = "approved"
                        p.save(update_fields=["first_deal_status"])
                    for s in suppliers[:140]:
                        if not ChangeRequest.objects.filter(
                            target_type="supplier", target_id=s.id
                        ).exists():
                            ChangeRequest.objects.create(
                                target_type="supplier", target_id=s.id,
                                requested_by=purchaser,
                                changes={"contact": f"演示联系人{s.id:03d}-v2"},
                                reason="演示变更归档", status="approved",
                                decided_by=quality, applied_version=2,
                            )
                            ArchiveVersion.objects.filter(
                                target_type="supplier", target_id=s.id, status="active"
                            ).update(status="archived")
                            s.contact = f"演示联系人{s.id:03d}-v2"
                            s.version = 2
                            s.save(update_fields=["contact", "version"])
                            ArchiveVersion.objects.create(
                                target_type="supplier", target_id=s.id, version=2,
                                data=services.supplier_data(s), status="active",
                                created_by=quality,
                            )
                    for p in products[:80]:
                        if not ChangeRequest.objects.filter(
                            target_type="product", target_id=p.id
                        ).exists():
                            ChangeRequest.objects.create(
                                target_type="product", target_id=p.id,
                                requested_by=purchaser,
                                changes={"specification": f"演示规格{p.id:03d}-v2"},
                                reason="演示品种变更归档", status="approved",
                                decided_by=quality, applied_version=2,
                            )
                            ArchiveVersion.objects.filter(
                                target_type="product", target_id=p.id, status="active"
                            ).update(status="archived")
                            p.specification = f"演示规格{p.id:03d}-v2"
                            p.version = 2
                            p.save(update_fields=["specification", "version"])
                            ArchiveVersion.objects.create(
                                target_type="product", target_id=p.id, version=2,
                                data=services.product_data(p), status="active",
                                created_by=quality,
                            )
                    for p in products[:300]:
                        s = p.supplier
                        if not PurchaseOrder.objects.filter(
                            supplier=s, product=p, created_by=purchaser
                        ).exists():
                            PurchaseOrder.objects.create(
                                supplier=s, product=p,
                                quantity=(p.id % 10) + 1,
                                unit_price=1000 + (p.id % 50) * 10,
                                supplier_version=s.version,
                                product_version=p.version,
                                snapshot=services.build_snapshot(s, p, clock.today()),
                                created_by=purchaser,
                            )

        approvals = None
        purchase_orders = None
        try:
            from gsp.models import ChangeRequest, FirstDeal, PurchaseOrder
        except ImportError:
            pass
        else:
            approvals = FirstDeal.objects.count() + ChangeRequest.objects.count()
            purchase_orders = PurchaseOrder.objects.count()
        self.stdout.write(
            "seed_gsp: users=%d suppliers=%d products=%d certificates=%d approvals=%s purchase_orders=%s seed=%d today=%s"
            % (
                User.objects.count(),
                Supplier.objects.count(),
                Product.objects.count(),
                Certificate.objects.count(),
                approvals,
                purchase_orders,
                SEED,
                clock.today().isoformat(),
            )
        )
