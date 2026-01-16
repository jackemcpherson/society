"""Tests for game persistence and database operations.

This module tests the GameRepository class and database schema to ensure
correct storage and retrieval of game state and action logs.
"""

import json
import tempfile
from pathlib import Path

import pytest

from society.core.engine import GameEngine
from society.core.models import ActionType, AgentType, Phase
from society.core.state import GameAction, GameConfig, PlayerConfig
from society.persistence import GameRepository


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)
    yield db_path
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def repository(temp_db):
    """Create a GameRepository instance for testing."""
    return GameRepository(temp_db)


@pytest.fixture
def sample_game_state():
    """Create a sample game state for testing."""
    config = GameConfig(random_seed=42)
    engine = GameEngine(config, god_mode="random")

    players = [
        PlayerConfig(name=f"Player{i}", agent_type=AgentType.RANDOM) for i in range(4)
    ]

    engine.initialize_game(players)
    return engine.state


class TestGameRepository:
    """Test the GameRepository class."""

    def test_repository_creation(self, repository, temp_db):
        """Test repository initialization creates schema."""
        assert temp_db.exists()

        with repository._connection() as conn:
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = {row["name"] for row in cursor.fetchall()}

            assert "games" in tables
            assert "actions" in tables
            assert "schema_version" in tables

    def test_create_game(self, repository, sample_game_state):
        """Test creating a new game record."""
        game_id = repository.create_game(sample_game_state)

        assert game_id == str(sample_game_state.game_id)

        game_data = repository.get_game(game_id)
        assert game_data is not None
        assert game_data["player_count"] == 4
        assert game_data["god_mode"] == "random"

        metadata = json.loads(game_data["metadata"])
        assert len(metadata["players"]) == 4

    def test_log_action(self, repository, sample_game_state):
        """Test logging an action."""
        game_id = repository.create_game(sample_game_state)

        action = GameAction(
            round=1,
            phase=Phase.MARKET,
            actor_id=sample_game_state.players[0].id,
            actor_name=sample_game_state.players[0].name,
            action_type=ActionType.PROPOSE_OFFER,
            payload={"give": 5, "receive": 3},
            success=True,
        )

        repository.log_action(game_id, action, sequence=1)

        actions = repository.get_actions(game_id)
        assert len(actions) == 1
        assert actions[0]["action_type"] == "propose_offer"
        assert actions[0]["sequence"] == 1
        assert json.loads(actions[0]["payload"])["give"] == 5

    def test_get_actions_with_limit(self, repository, sample_game_state):
        """Test retrieving actions with limit."""
        game_id = repository.create_game(sample_game_state)

        for i in range(10):
            action = GameAction(
                round=1,
                phase=Phase.NEGOTIATION,
                actor_id=sample_game_state.players[0].id,
                actor_name="Test",
                action_type=ActionType.PROPOSE_OFFER,
            )
            repository.log_action(game_id, action, sequence=i)

        actions = repository.get_actions(game_id, limit=5)
        assert len(actions) == 5

        actions = repository.get_actions(game_id, from_sequence=5, limit=3)
        assert len(actions) == 3
        assert actions[0]["sequence"] == 5

    def test_complete_game(self, repository, sample_game_state):
        """Test marking a game as completed."""
        game_id = repository.create_game(sample_game_state)

        sample_game_state.is_terminal = True
        sample_game_state.round = 10
        from society.core.models import VictoryType

        sample_game_state.victory_type = VictoryType.STANDARD
        sample_game_state.winners = [sample_game_state.players[0].id]

        repository.complete_game(game_id, sample_game_state)

        game_data = repository.get_game(game_id)
        assert game_data["completed_at"] is not None
        assert game_data["rounds_played"] == 10
        assert game_data["victory_type"] == "standard"

        winners = json.loads(game_data["winners"])
        assert len(winners) == 1

    def test_list_games(self, repository):
        """Test listing games."""
        config = GameConfig(random_seed=42)

        for i in range(5):
            engine = GameEngine(config, god_mode="random")
            players = [
                PlayerConfig(name=f"P{j}", agent_type=AgentType.RANDOM)
                for j in range(4)
            ]
            engine.initialize_game(players)
            repository.create_game(engine.state)

        games = repository.list_games()
        assert len(games) == 5

        games = repository.list_games(limit=2)
        assert len(games) == 2

        games = repository.list_games(limit=2, offset=2)
        assert len(games) == 2

    def test_list_completed_games(self, repository, sample_game_state):
        """Test listing only completed games."""
        game_id1 = repository.create_game(sample_game_state)

        config = GameConfig(random_seed=43)
        engine = GameEngine(config, god_mode="random")
        players = [
            PlayerConfig(name=f"P{j}", agent_type=AgentType.RANDOM) for j in range(4)
        ]
        engine.initialize_game(players)
        game_id2 = repository.create_game(engine.state)

        sample_game_state.is_terminal = True
        from society.core.models import VictoryType

        sample_game_state.victory_type = VictoryType.STANDARD
        sample_game_state.winners = [sample_game_state.players[0].id]
        repository.complete_game(game_id1, sample_game_state)

        all_games = repository.list_games()
        assert len(all_games) == 2

        completed_games = repository.list_games(completed_only=True)
        assert len(completed_games) == 1
        assert completed_games[0]["id"] == game_id1

    def test_delete_game(self, repository, sample_game_state):
        """Test deleting a game."""
        game_id = repository.create_game(sample_game_state)

        action = GameAction(
            round=1,
            phase=Phase.MARKET,
            actor_id=sample_game_state.players[0].id,
            actor_name="Test",
            action_type=ActionType.PROPOSE_OFFER,
        )
        repository.log_action(game_id, action, sequence=1)

        assert repository.get_game(game_id) is not None
        assert len(repository.get_actions(game_id)) == 1

        deleted = repository.delete_game(game_id)
        assert deleted is True

        assert repository.get_game(game_id) is None
        assert len(repository.get_actions(game_id)) == 0

        deleted_again = repository.delete_game(game_id)
        assert deleted_again is False

    def test_get_game_stats(self, repository, sample_game_state):
        """Test getting game statistics."""
        game_id = repository.create_game(sample_game_state)

        for i in range(10):
            action = GameAction(
                round=i // 3 + 1,
                phase=Phase.NEGOTIATION,
                actor_id=sample_game_state.players[0].id,
                actor_name="Test",
                action_type=ActionType.PROPOSE_OFFER,
                success=i % 5 != 0,
            )
            repository.log_action(game_id, action, sequence=i)

        stats = repository.get_game_stats(game_id)
        assert stats is not None
        assert stats["total_actions"] == 10
        assert stats["unique_rounds"] == 4
        assert stats["failed_actions"] == 2

    def test_get_nonexistent_game(self, repository):
        """Test getting a game that doesn't exist."""
        game_data = repository.get_game("nonexistent-id")
        assert game_data is None

        stats = repository.get_game_stats("nonexistent-id")
        assert stats is None


class TestDatabaseSchema:
    """Test database schema and constraints."""

    def test_foreign_key_cascade(self, repository, sample_game_state):
        """Test that deleting a game cascades to actions."""
        game_id = repository.create_game(sample_game_state)

        for i in range(5):
            action = GameAction(
                round=1,
                phase=Phase.NEGOTIATION,
                actor_id=sample_game_state.players[0].id,
                actor_name="Test",
                action_type=ActionType.PROPOSE_OFFER,
            )
            repository.log_action(game_id, action, sequence=i)

        assert len(repository.get_actions(game_id)) == 5

        repository.delete_game(game_id)

        assert len(repository.get_actions(game_id)) == 0

    def test_action_ordering(self, repository, sample_game_state):
        """Test that actions are retrieved in sequence order."""
        game_id = repository.create_game(sample_game_state)

        sequences = [3, 1, 4, 2, 5]
        for seq in sequences:
            action = GameAction(
                round=1,
                phase=Phase.NEGOTIATION,
                actor_id=sample_game_state.players[0].id,
                actor_name="Test",
                action_type=ActionType.PROPOSE_OFFER,
                payload={"sequence": seq},
            )
            repository.log_action(game_id, action, sequence=seq)

        actions = repository.get_actions(game_id)
        retrieved_sequences = [a["sequence"] for a in actions]

        assert retrieved_sequences == sorted(sequences)


class TestPersistenceIntegration:
    """Integration tests for persistence with game engine."""

    def test_persist_complete_game(self, repository):
        """Test persisting a complete game with actions."""
        config = GameConfig(random_seed=42, max_rounds=10)
        engine = GameEngine(config, god_mode="random")

        players = [
            PlayerConfig(name=f"Player{i}", agent_type=AgentType.RANDOM)
            for i in range(4)
        ]

        engine.initialize_game(players)

        game_id = repository.create_game(engine.state)

        for i in range(5):
            action = GameAction(
                round=engine.state.round,
                phase=engine.state.phase,
                actor_id=None,
                actor_name="System",
                action_type=ActionType.SELECT_EVENT,
                payload={"from_phase": engine.state.phase.value},
            )
            repository.log_action(game_id, action, sequence=i)

        actions = repository.get_actions(game_id)
        assert len(actions) == 5
        assert all(a["game_id"] == game_id for a in actions)

    def test_json_serialization(self, repository, sample_game_state):
        """Test JSON serialization of complex payloads."""
        game_id = repository.create_game(sample_game_state)

        complex_payload = {
            "nested": {"data": [1, 2, 3]},
            "string": "test",
            "number": 42,
            "boolean": True,
        }

        action = GameAction(
            round=1,
            phase=Phase.MARKET,
            actor_id=sample_game_state.players[0].id,
            actor_name="Test",
            action_type=ActionType.PROPOSE_OFFER,
            payload=complex_payload,
            state_delta={"wealth_changes": {"player1": 10, "player2": -10}},
        )

        repository.log_action(game_id, action, sequence=1)

        actions = repository.get_actions(game_id)
        retrieved_payload = json.loads(actions[0]["payload"])
        retrieved_delta = json.loads(actions[0]["state_delta"])

        assert retrieved_payload == complex_payload
        assert retrieved_delta["wealth_changes"]["player1"] == 10
