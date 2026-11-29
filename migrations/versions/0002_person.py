"""Add synthetic person clues without altering historical executions."""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('synthetic_records', sa.Column('name', sa.String(128)))
    op.add_column('synthetic_records', sa.Column('event_year', sa.Integer()))
    op.add_column('synthetic_records', sa.Column('region', sa.String(2)))


def downgrade():
    for field in ('region', 'event_year', 'name'):
        op.drop_column('synthetic_records', field)
