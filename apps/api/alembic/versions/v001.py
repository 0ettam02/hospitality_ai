from pathlib import Path
from alembic import op

revision = "001"
down_revision = None


def upgrade():
    for statement in Path(__file__).with_suffix(".sql").read_text().split(";"):
        if statement.strip():
            op.get_bind().exec_driver_sql(statement)


def downgrade():
    raise RuntimeError("Restore a pre-migration backup instead of deleting hotel data")
