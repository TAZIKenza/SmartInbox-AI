from sqlalchemy import create_engine, inspect

from app.db import Base
from app import models


def test_connector_tables_are_defined():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    names = set(inspect(engine).get_table_names())
    assert {"connected_accounts", "external_messages", "sync_runs"} <= names
