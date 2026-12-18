
from logging.config import fileConfig

from alembic import context

from src.database import Base, engine, DATABASE_URL
from src import models


# Alembic yapilandirmasi
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# SQLAlchemy modellerinin tablo bilgileri
target_metadata = Base.metadata


# Veri tabanina baglanmadan SQL uretme
def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True
    )

    with context.begin_transaction():
        context.run_migrations()


# Veri tabanina baglanarak migration calistirma
def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
