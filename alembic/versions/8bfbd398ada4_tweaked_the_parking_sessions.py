from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '8bfbd398ada4'
down_revision: Union[str, None] = 'af1c0ca93303'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ✅ Rename enum (important)
session_type_enum = postgresql.ENUM(
    'HOURLY', 'DAILY', 'MONTHLY',
    name='session_type'
)

payment_status_enum = postgresql.ENUM(
    'PENDING', 'PAID', 'REFUNDED', 'FAILED',
    name='paymentstatus'
)


def upgrade() -> None:
    # ✅ 1. Create ENUM first
    session_type_enum.create(op.get_bind(), checkfirst=True)

    # ✅ 2. Add column with TEMP default (to avoid NOT NULL crash)
    op.add_column(
        'parking_sessions',
        sa.Column(
            'type',
            session_type_enum,
            nullable=False,
            server_default='HOURLY'  # 👈 important
        )
    )

    # ✅ 3. Remove default (clean schema)
    op.alter_column('parking_sessions', 'type', server_default=None)

    # ✅ 4. Drop old column
    op.drop_column('parking_sessions', 'payment_status')


def downgrade() -> None:
    # ✅ 1. Recreate old enum FIRST
    payment_status_enum.create(op.get_bind(), checkfirst=True)

    # ✅ 2. Add column back (with default to avoid crash)
    op.add_column(
        'parking_sessions',
        sa.Column(
            'payment_status',
            payment_status_enum,
            nullable=False,
            server_default='PENDING'
        )
    )

    # ✅ 3. Remove default
    op.alter_column('parking_sessions', 'payment_status', server_default=None)

    # ✅ 4. Drop new column
    op.drop_column('parking_sessions', 'type')

    # ✅ 5. Drop enum (optional cleanup)
    session_type_enum.drop(op.get_bind(), checkfirst=True)