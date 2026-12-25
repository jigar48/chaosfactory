from alembic import context
from sqlalchemy import create_engine
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chaosfactory.db import Base
url = context.config.get_main_option('sqlalchemy.url'); e = create_engine(url)
with e.connect() as c:
    context.configure(connection=c, target_metadata=Base.metadata, render_as_batch=url.startswith('sqlite'), compare_type=True)
    with context.begin_transaction(): context.run_migrations()
    c.commit()
