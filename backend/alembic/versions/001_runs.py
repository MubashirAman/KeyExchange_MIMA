"""Create the KeyExchange timeline store."""

import sqlalchemy as sa
from alembic import op

revision = "kx001"
down_revision = None


def upgrade():
    op.create_table(
        "kx_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created", sa.String(40), nullable=False),
        sa.Column("method", sa.String(16), nullable=False),
        sa.Column("scenario", sa.String(2), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("record", sa.JSON(), nullable=False),
    )
    op.create_index("ix_kx_runs_created", "kx_runs", ["created"])


def downgrade():
    op.drop_table("kx_runs")
