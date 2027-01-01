from alembic import op

revision = "0002_connectors"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _tables():
    from app import models
    return [models.ConnectedAccount, models.ExternalMessage, models.SyncRun]


def upgrade():
    # checkfirst: on a new database, 0001 already creates every model table.
    for model in _tables():
        model.__table__.create(bind=op.get_bind(), checkfirst=True)


def downgrade():
    for model in reversed(_tables()):
        model.__table__.drop(bind=op.get_bind(), checkfirst=True)
