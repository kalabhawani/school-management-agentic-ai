
from alembic import op
import sqlalchemy as sa


revision = "0002_expand_user_roles"
down_revision = "0001_auth_tables"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint(
        "ck_users_role_super_admin",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_role_allowed",
        "users",
        "role IN ('SUPER_ADMIN', 'ADMIN', 'FACULTY')",
    )


def downgrade():
    connection = op.get_bind()

    unsupported_roles = connection.execute(
        sa.text(
            """
            SELECT COUNT(*)
            FROM users
            WHERE role NOT IN ('SUPER_ADMIN')
            """
        )
    ).scalar_one()

    if unsupported_roles:
        raise RuntimeError(
            "Cannot downgrade: users with ADMIN or FACULTY roles exist."
        )

    op.drop_constraint(
        "ck_users_role_allowed",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_role_super_admin",
        "users",
        "role = 'SUPER_ADMIN'",
    )
