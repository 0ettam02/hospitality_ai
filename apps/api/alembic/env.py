from alembic import context
from app.repositories.db import engine

with engine().connect() as connection:
    context.configure(connection=connection, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
