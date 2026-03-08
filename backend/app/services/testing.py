"""Operations used by the isolated end-to-end test server."""

from sqlalchemy import Engine, MetaData


def reset_database(engine: Engine, metadata: MetaData) -> None:
    """Clear the in-memory database and prepare its schema for a new journey."""
    with engine.begin() as connection:
        metadata.drop_all(connection)
        metadata.create_all(connection)