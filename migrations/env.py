from alembic import context

from app.db.base import Base
from app.db.database import engine
from app.models import opportunity, student_profile, user  # noqa: F401

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
