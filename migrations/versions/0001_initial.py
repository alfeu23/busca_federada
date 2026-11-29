"""Initial PostgreSQL schema."""
from alembic import op
import sqlalchemy as sa
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('nodes', sa.Column('id', sa.String(40), primary_key=True), sa.Column('metadata_json', sa.JSON(), nullable=False))
    op.create_table('datasets', sa.Column('id', sa.String(80), primary_key=True), sa.Column('manifest', sa.JSON(), nullable=False))
    op.create_table('synthetic_records', sa.Column('id', sa.String(80), primary_key=True), sa.Column('node_id', sa.String(40), sa.ForeignKey('nodes.id'), nullable=False), sa.Column('act', sa.String(20), nullable=False), sa.Column('token', sa.String(128), nullable=False))
    for field in ('node_id', 'act', 'token'):
        op.create_index('ix_synthetic_records_' + field, 'synthetic_records', [field])
    op.create_table('executions', sa.Column('id', sa.String(36), primary_key=True), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False), sa.Column('finished_at', sa.DateTime(timezone=True)), sa.Column('status', sa.String(30), nullable=False), sa.Column('snapshot', sa.JSON(), nullable=False), sa.Column('result', sa.JSON()))
    op.create_table('audit_events', sa.Column('execution_id', sa.String(36), sa.ForeignKey('executions.id'), primary_key=True), sa.Column('sequence', sa.Integer(), primary_key=True), sa.Column('data', sa.JSON(), nullable=False))


def downgrade():
    for table in ('audit_events', 'executions', 'synthetic_records', 'datasets', 'nodes'):
        op.drop_table(table)
