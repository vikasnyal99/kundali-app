"""Track guest activity for automatic retention. Existing guests get a full grace period."""
from alembic import op
import sqlalchemy as sa

revision = '003'
down_revision = '002'

def upgrade():
    op.add_column('app_users', sa.Column('last_active_at', sa.DateTime(timezone=True), nullable=True))
    op.execute('UPDATE app_users SET last_active_at = CURRENT_TIMESTAMP')
    op.alter_column('app_users', 'last_active_at', nullable=False)

def downgrade():
    op.drop_column('app_users', 'last_active_at')
