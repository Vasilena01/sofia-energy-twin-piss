"""Create all tables via SQLAlchemy metadata (simpler than Alembic for a demo)."""
from __future__ import annotations

from api.core.db import Base, engine
from api.models import orm  # noqa: F401 — triggers mapper registration


def main() -> None:
    print("[schema] creating tables...")
    Base.metadata.create_all(bind=engine)
    print("[schema] done.")


if __name__ == "__main__":
    main()
