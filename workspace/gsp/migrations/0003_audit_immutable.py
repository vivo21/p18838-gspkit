"""审计表只增不改：数据库触发器拒绝 UPDATE/DELETE/TRUNCATE。"""
from django.db import migrations

FORWARD = [
    """CREATE OR REPLACE FUNCTION gsp_auditlog_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'gsp_auditlog is append-only';
END;
$$ LANGUAGE plpgsql;""",
    "DROP TRIGGER IF EXISTS gsp_auditlog_no_update_delete ON gsp_auditlog;",
    """CREATE TRIGGER gsp_auditlog_no_update_delete
BEFORE UPDATE OR DELETE ON gsp_auditlog
FOR EACH ROW EXECUTE FUNCTION gsp_auditlog_immutable();""",
    "DROP TRIGGER IF EXISTS gsp_auditlog_no_truncate ON gsp_auditlog;",
    """CREATE TRIGGER gsp_auditlog_no_truncate
BEFORE TRUNCATE ON gsp_auditlog
FOR EACH STATEMENT EXECUTE FUNCTION gsp_auditlog_immutable();""",
]

REVERSE = [
    "DROP TRIGGER IF EXISTS gsp_auditlog_no_update_delete ON gsp_auditlog;",
    "DROP TRIGGER IF EXISTS gsp_auditlog_no_truncate ON gsp_auditlog;",
    "DROP FUNCTION IF EXISTS gsp_auditlog_immutable();",
]


def apply(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:
        for sql in FORWARD:
            cursor.execute(sql)


def unapply(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:
        for sql in REVERSE:
            cursor.execute(sql)


class Migration(migrations.Migration):
    dependencies = [
        ("gsp", "0002_certificate_replaced_by_certificate_status_and_more"),
    ]
    operations = [
        migrations.RunPython(apply, unapply),
    ]
