from alembic import context
from models import Base


def migrate(connection):
    context.configure(
        connection=connection, target_metadata=Base.metadata, version_table="kx_version"
    )
    with context.begin_transaction():
        context.run_migrations()


if context.config.attributes.get("connection") is not None:
    migrate(context.config.attributes["connection"])
else:
    from app.database import connect

    engine = connect()
    with engine.begin() as conn:
        migrate(conn)
    engine.dispose()
