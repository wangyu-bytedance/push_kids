from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from push_kids.children import curriculum_models  # noqa: F401 - ORM registration
from push_kids.curriculum_progress import models as progress_models  # noqa: F401
from push_kids.footprints import (
    models as footprint_models,  # noqa: F401 - explicit ORM registration
)
from push_kids.knowledge import (  # noqa: F401
    content_models,
    education_targets,
    historical_models,  # noqa: F401 - ORM registration
    identity_models,  # noqa: F401 - ORM registration
    learning_context,  # noqa: F401 - ORM registration
    review_models,  # noqa: F401 - ORM registration
)
from push_kids.learning import education_models as learning_education_models  # noqa: F401
from push_kids.learning import intake_models  # noqa: F401 - ORM registration
from push_kids.learning_suggestions import models as suggestion_models  # noqa: F401
from push_kids.material_analysis import models as material_models  # noqa: F401
from push_kids.mistakes import education_models as mistake_education_models  # noqa: F401
from push_kids.mistakes import models as mistake_models  # noqa: F401 - ORM registration
from push_kids.persistence import education_operations  # noqa: F401
from push_kids.persistence.models import Base
from push_kids.platform.config import Settings
from push_kids.review_worksheets import models as worksheet_models  # noqa: F401
from sqlalchemy import engine_from_config, pool

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def database_url() -> str:
    return Settings().resolved_database_url.replace("%", "%%")


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = database_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:

        def include_object(object_, name, type_, reflected, compare_to):
            return not (
                type_ == "check_constraint"
                and connection.dialect.name == "mysql"
                and connection.dialect.server_version_info < (8, 0, 16)
            )

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
