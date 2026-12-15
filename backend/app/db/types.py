"""Cross-dialect SQLAlchemy column types (PostgreSQL-first, test-friendly)."""

from sqlalchemy import BigInteger, Integer, JSON
from sqlalchemy.dialects.postgresql import JSONB

# Uses native JSONB in PostgreSQL (Neon) and falls back to JSON in SQLite tests.
JSONBType = JSON().with_variant(JSONB(), "postgresql")

# Uses BIGINT in PostgreSQL and INTEGER in SQLite so autoincrement works in tests.
BigIntPK = BigInteger().with_variant(Integer(), "sqlite")
