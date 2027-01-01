"""Локальные учетные записи и роли."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"


def upgrade():
    op.add_column("users", sa.Column("username", sa.String(32)))
    op.add_column("users", sa.Column("password_hash", sa.String(255)))
    op.add_column("users", sa.Column("role", sa.String(16), nullable=False, server_default="student"))
    op.add_column("users", sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"))
    op.create_unique_constraint("uq_users_username", "users", ["username"])
    op.create_check_constraint("ck_users_role", "users", "role IN ('student', 'admin')")


def downgrade():
    op.drop_constraint("ck_users_role", "users")
    op.drop_constraint("uq_users_username", "users")
    for field in ("token_version", "role", "password_hash", "username"):
        op.drop_column("users", field)
