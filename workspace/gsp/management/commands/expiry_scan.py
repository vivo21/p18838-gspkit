"""到期扫描命令：由可注入时钟驱动，生成效期预警并冻结过期主体。"""
from django.core.management.base import BaseCommand

from gsp.models import User
from gsp.services import expiry_scan


class Command(BaseCommand):
    help = "扫描有效证照，生成 90/30/7 天与过期预警，并冻结过期供应商/品种"

    def handle(self, *args, **options):
        actor = User.objects.filter(role="quality").order_by("id").first()
        result = expiry_scan(actor)
        self.stdout.write(
            "expiry_scan: alerts_created=%d suppliers_frozen=%d products_frozen=%d"
            % (
                result["alerts_created"],
                result["suppliers_frozen"],
                result["products_frozen"],
            )
        )
