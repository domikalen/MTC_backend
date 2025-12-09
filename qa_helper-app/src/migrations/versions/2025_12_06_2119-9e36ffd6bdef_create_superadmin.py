"""create_superadmin

Revision ID: 9e36ffd6bdef
Revises: 00229ec4331e
Create Date: 2025-12-06 21:19:31.193823

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from core.config import settings
from core.security import hash_password

# revision identifiers, used by Alembic.
revision: str = "9e36ffd6bdef"
down_revision: Union[str, Sequence[str], None] = "00229ec4331e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    email = settings.superadmin.email
    username = settings.superadmin.username
    first_name = settings.superadmin.first_name
    last_name = settings.superadmin.last_name
    password_hash = hash_password(settings.superadmin.password)

    exists = bind.execute(
        sa.text(
            "SELECT 1 FROM users "
            "WHERE role = 'SUPERADMIN' OR email = :email LIMIT 1"
        ),
        {"email": email},
    ).scalar()

    if not exists:
        bind.execute(
            sa.text(
                """
                INSERT INTO users
                    (email, username, first_name, last_name,
                     password_hash, role, is_active, is_admin, email_verified)
                VALUES
                    (:email, :username, :first_name, :last_name,
                     :password_hash, 'SUPERADMIN', true, true, true)
                """
            ),
            {
                "email": email,
                "username": username,
                "first_name": first_name,
                "last_name": last_name,
                "password_hash": password_hash,
            },
        )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text("DELETE FROM users WHERE email = :email"),
        {"email": settings.superadmin.email},
    )
