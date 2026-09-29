"""Phase 5 migrations accept only the connection supplied by the private runner."""
from alembic import context

connection = context.config.attributes.get('connection')
if connection is None or context.is_offline_mode():
    raise RuntimeError('schema_revision_mismatch')
context.configure(connection=connection, transactional_ddl=True, compare_type=False)
with context.begin_transaction():
    context.run_migrations()
