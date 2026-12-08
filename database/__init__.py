import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from .models import Base

URL = os.getenv("DATABASE_URL", "postgresql+psycopg://asset_app:change_me_local_only@localhost:5432/it_asset_management")
engine = create_engine(URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def init_db():
    Base.metadata.create_all(engine)
    # Additive, backwards-compatible upgrades for databases created in Milestone 1.
    upgrades = [
        "ALTER TABLE employees ADD COLUMN IF NOT EXISTS phone VARCHAR(40)",
        "ALTER TABLE employees ADD COLUMN IF NOT EXISTS manager_employee_id VARCHAR(30) REFERENCES employees(employee_id)",
        "ALTER TABLE employees ADD COLUMN IF NOT EXISTS employee_state VARCHAR(20) NOT NULL DEFAULT 'Active'",
        "ALTER TABLE employees ADD COLUMN IF NOT EXISTS exit_date DATE",
        "ALTER TABLE assets ADD COLUMN IF NOT EXISTS processor VARCHAR(120)",
        "ALTER TABLE assets ADD COLUMN IF NOT EXISTS ram VARCHAR(60)",
        "ALTER TABLE assets ADD COLUMN IF NOT EXISTS storage VARCHAR(100)",
        "ALTER TABLE assignments ADD COLUMN IF NOT EXISTS issue_condition VARCHAR(30)",
        "ALTER TABLE assignments ADD COLUMN IF NOT EXISTS notes TEXT",
    ]
    with engine.begin() as conn:
        for statement in upgrades:
            conn.execute(text(statement))

def next_code(db, prefix: str, table: str, column: str, width: int = 5) -> str:
    # Transaction-scoped advisory lock serializes ID allocation across app workers.
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"it_asset_management:{prefix}"})
    last = db.execute(text(f"SELECT COALESCE(MAX(CAST(SUBSTRING({column} FROM '[0-9]+$') AS BIGINT)), 0) FROM {table}")).scalar_one()
    return f"{prefix}-{int(last) + 1:0{width}d}"
