"""seed_superadmin

Revision ID: 00229ec4331e
Revises: 3050869ab26f
Create Date: 2025-12-06 19:52:09.905785
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from core.config import settings
from core.security import hash_password


# revision identifiers, used by Alembic.
revision: str = "00229ec4331e"
down_revision: Union[str, Sequence[str], None] = "3050869ab26f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Seed initial superadmin user if it does not exist."""
    connection = op.get_bind()

    email = settings.superadmin.email
    username = settings.superadmin.username
    first_name = settings.superadmin.first_name
    last_name = settings.superadmin.last_name
    password_hash = hash_password(settings.superadmin.password)

    exists = connection.execute(
        sa.text(
            """
            SELECT 1
            FROM users
            WHERE email = :email OR username = :username
            LIMIT 1
            """
        ),
        {"email": email, "username": username},
    ).scalar()

    if not exists:
        connection.execute(
            sa.text(
                """
                INSERT INTO users
                    (email,
                     username,
                     first_name,
                     last_name,
                     password_hash,
                     role,
                     is_active,
                     is_admin,
                     email_verified)
                VALUES
                    (:email,
                     :username,
                     :first_name,
                     :last_name,
                     :password_hash,
                     'SUPERADMIN',
                     true,
                     true,
                     true)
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
    """Remove seeded superadmin user."""
    connection = op.get_bind()
    email = settings.superadmin.email

    connection.execute(
        sa.text("DELETE FROM users WHERE email = :email"),
        {"email": email},
    )
