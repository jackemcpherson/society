"""Game persistence and database layer.

This package provides SQLite-based persistence for game state, action logs,
and replay functionality.
"""

from society.persistence.repository import GameRepository
from society.persistence.schema import SCHEMA, SCHEMA_VERSION

__all__ = [
    "SCHEMA",
    "SCHEMA_VERSION",
    "GameRepository",
]
