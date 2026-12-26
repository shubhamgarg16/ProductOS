"""product folders"""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('workspaces', sa.Column('slug', sa.String(length=60), nullable=True))
    op.create_index('ix_workspaces_slug', 'workspaces', ['slug'], unique=True)


def downgrade() -> None:
    op.drop_index('ix_workspaces_slug', table_name='workspaces')
    op.drop_column('workspaces', 'slug')
