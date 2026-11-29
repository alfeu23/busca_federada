"""Geographic names and local access control."""
from alembic import op
import sqlalchemy as sa
from ref05.db import User, LoginSession
from ref05.places import LEGACY
revision = '0003'
down_revision = '0002'
branch_labels = depends_on = None


def upgrade():
    op.alter_column('synthetic_records', 'region', type_=sa.String(100))
    bind = op.get_bind()
    User.__table__.create(bind)
    LoginSession.__table__.create(bind)
    import json
    for old, new in LEGACY.items():
        bind.execute(sa.text("UPDATE nodes SET metadata_json = jsonb_set(metadata_json::jsonb, '{region}', CAST(:value AS jsonb))::json WHERE metadata_json->>'region' = :old"), dict(value=json.dumps(new), old=old))
        bind.execute(sa.text('UPDATE synthetic_records SET region=:new WHERE region=:old'), dict(new=new, old=old))


def downgrade():
    LoginSession.__table__.drop(op.get_bind())
    User.__table__.drop(op.get_bind())
