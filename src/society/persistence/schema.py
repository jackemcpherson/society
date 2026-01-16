"""Database schema for Society game persistence.

This module defines the SQLite schema for storing game state, action logs,
and replay data.
"""

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    completed_at TEXT,
    config JSON NOT NULL,
    player_count INTEGER NOT NULL,
    god_mode TEXT NOT NULL,
    rounds_played INTEGER DEFAULT 0,
    victory_type TEXT,
    winners JSON,
    final_state JSON,
    metadata JSON
);

CREATE TABLE IF NOT EXISTS actions (
    id TEXT PRIMARY KEY,
    game_id TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    timestamp TEXT NOT NULL,
    round INTEGER NOT NULL,
    phase TEXT NOT NULL,
    actor_id TEXT,
    actor_name TEXT NOT NULL,
    action_type TEXT NOT NULL,
    payload JSON,
    success INTEGER NOT NULL,
    error_message TEXT,
    state_delta JSON,
    FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_actions_game_id
ON actions(game_id);

CREATE INDEX IF NOT EXISTS idx_actions_sequence
ON actions(game_id, sequence);

CREATE INDEX IF NOT EXISTS idx_actions_round_phase
ON actions(game_id, round, phase);

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY
);
"""
