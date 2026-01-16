"""Game persistence repository using SQLite.

This module provides the GameRepository class for storing and retrieving
game state, action logs, and replay data.
"""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from society.core.state import GameAction, GameState
from society.persistence.schema import SCHEMA, SCHEMA_VERSION


class GameRepository:
    """SQLite database repository for game persistence.

    Handles all database operations for storing games, actions, and state.

    Attributes:
        db_path: Path to the SQLite database file.
    """

    def __init__(self, db_path: str | Path) -> None:
        """Initialize the repository.

        Args:
            db_path: Path to the SQLite database file. Created if it doesn't exist.
        """
        self.db_path = Path(db_path)
        self._init_schema()

    def _init_schema(self) -> None:
        """Initialize the database schema if needed."""
        with self._connection() as conn:
            conn.executescript(SCHEMA)

            cursor = conn.execute("SELECT version FROM schema_version LIMIT 1")
            row = cursor.fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO schema_version (version) VALUES (?)",
                    (SCHEMA_VERSION,),
                )

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Create a database connection context.

        Yields:
            SQLite connection with row factory configured.
        """
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def create_game(self, state: GameState) -> str:
        """Insert a new game record.

        Args:
            state: Initial game state.

        Returns:
            The game ID as a string.
        """
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO games
                (id, created_at, config, player_count, god_mode, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(state.game_id),
                    state.created_at.isoformat(),
                    state.config.model_dump_json(),
                    state.player_count,
                    state.god.mode.value,
                    json.dumps(
                        {
                            "players": [
                                {
                                    "id": str(p.id),
                                    "name": p.name,
                                    "industry": p.industry.value,
                                }
                                for p in state.players
                            ]
                        }
                    ),
                ),
            )
        return str(state.game_id)

    def log_action(
        self,
        game_id: str,
        action: GameAction,
        sequence: int,
    ) -> None:
        """Insert an action into the log.

        Args:
            game_id: The game this action belongs to.
            action: The action to log.
            sequence: Sequence number for ordering.
        """
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO actions
                (id, game_id, sequence, timestamp, round, phase, actor_id,
                 actor_name, action_type, payload, success, error_message,
                 state_delta)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(action.id),
                    game_id,
                    sequence,
                    action.timestamp.isoformat(),
                    action.round,
                    action.phase.value,
                    str(action.actor_id) if action.actor_id else None,
                    action.actor_name,
                    action.action_type.value,
                    json.dumps(action.payload),
                    1 if action.success else 0,
                    action.error_message,
                    json.dumps(action.state_delta),
                ),
            )

    def complete_game(
        self,
        game_id: str,
        final_state: GameState,
    ) -> None:
        """Mark a game as completed.

        Args:
            game_id: The game ID.
            final_state: Final state of the game.
        """
        with self._connection() as conn:
            conn.execute(
                """
                UPDATE games
                SET completed_at = ?,
                    rounds_played = ?,
                    victory_type = ?,
                    winners = ?,
                    final_state = ?
                WHERE id = ?
                """,
                (
                    final_state.created_at.isoformat(),
                    final_state.round,
                    (
                        final_state.victory_type.value
                        if final_state.victory_type
                        else None
                    ),
                    json.dumps([str(w) for w in final_state.winners]),
                    final_state.model_dump_json(),
                    game_id,
                ),
            )

    def get_game(self, game_id: str) -> dict | None:
        """Retrieve game metadata.

        Args:
            game_id: The game ID to retrieve.

        Returns:
            Dictionary with game data, or None if not found.
        """
        with self._connection() as conn:
            cursor = conn.execute(
                """
                SELECT id, created_at, completed_at, config, player_count,
                       god_mode, rounds_played, victory_type, winners,
                       final_state, metadata
                FROM games
                WHERE id = ?
                """,
                (game_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None

            return dict(row)

    def get_actions(
        self,
        game_id: str,
        from_sequence: int = 0,
        limit: int | None = None,
    ) -> list[dict]:
        """Retrieve actions for a game.

        Args:
            game_id: The game ID.
            from_sequence: Start from this sequence number (inclusive).
            limit: Maximum number of actions to return.

        Returns:
            List of action dictionaries ordered by sequence.
        """
        with self._connection() as conn:
            query = """
                SELECT id, game_id, sequence, timestamp, round, phase,
                       actor_id, actor_name, action_type, payload, success,
                       error_message, state_delta
                FROM actions
                WHERE game_id = ? AND sequence >= ?
                ORDER BY sequence ASC
            """

            params = [game_id, from_sequence]

            if limit is not None:
                query += " LIMIT ?"
                params.append(limit)

            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def list_games(
        self,
        completed_only: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        """List games in the database.

        Args:
            completed_only: Only return completed games.
            limit: Maximum number of games to return.
            offset: Number of games to skip.

        Returns:
            List of game metadata dictionaries.
        """
        with self._connection() as conn:
            query = """
                SELECT id, created_at, completed_at, config, player_count,
                       god_mode, rounds_played, victory_type, winners, metadata
                FROM games
            """

            params = []
            if completed_only:
                query += " WHERE completed_at IS NOT NULL"

            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def delete_game(self, game_id: str) -> bool:
        """Delete a game and all its actions.

        Args:
            game_id: The game ID to delete.

        Returns:
            True if the game was deleted, False if it didn't exist.
        """
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM games WHERE id = ?", (game_id,))
            return cursor.rowcount > 0

    def get_game_stats(self, game_id: str) -> dict | None:
        """Get statistics for a game.

        Args:
            game_id: The game ID.

        Returns:
            Dictionary with game statistics, or None if game not found.
        """
        with self._connection() as conn:
            cursor = conn.execute(
                """
                SELECT
                    COUNT(*) as total_actions,
                    COUNT(DISTINCT round) as unique_rounds,
                    SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failed_actions
                FROM actions
                WHERE game_id = ?
                """,
                (game_id,),
            )
            row = cursor.fetchone()
            if row is None or row["total_actions"] == 0:
                return None

            return dict(row)
