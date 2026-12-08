"""Add database-backed application users and roles."""
from alembic import op
import sqlalchemy as sa
revision = "0002_app_users"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "app_users",
        sa.Column("email", sa.String(length=255), primary_key=True),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("role", sa.String(length=30), server_default="Read-only", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("role IN ('Administrator','IT Staff','Manager','Read-only')"),
    )

def downgrade():
    op.drop_table("app_users")
