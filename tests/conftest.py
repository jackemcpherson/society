"""Pytest configuration and fixtures for Society tests.

This module provides reusable fixtures for testing the game.
"""

from uuid import uuid4

import pytest

from society.agents.random_agent import RandomAgent
from society.core.engine import GameEngine
from society.core.models import AgentType, Industry, Role
from society.core.state import GameConfig, Player, PlayerConfig
from society.god.random_god import RandomGodAgent


@pytest.fixture
def game_config() -> GameConfig:
    """Create a standard game configuration with a fixed seed.

    Returns:
        GameConfig with reproducible randomness.
    """
    return GameConfig(
        victory_threshold=30,
        god_reserve=15,
        negotiation_rounds=3,
        max_rounds=50,
        min_starting_wealth=5,
        max_starting_wealth=10,
        random_seed=42,
    )


@pytest.fixture
def fast_game_config() -> GameConfig:
    """Create a game config that finishes quickly for testing.

    Returns:
        GameConfig with low victory threshold and fewer rounds.
    """
    return GameConfig(
        victory_threshold=20,
        god_reserve=10,
        negotiation_rounds=2,
        max_rounds=30,
        min_starting_wealth=8,
        max_starting_wealth=12,
        random_seed=42,
    )


@pytest.fixture
def player_configs_4() -> list[PlayerConfig]:
    """Create configuration for 4 players.

    Returns:
        List of 4 PlayerConfig objects with random agents.
    """
    return [
        PlayerConfig(name="Alice", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Bob", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Carol", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Dave", agent_type=AgentType.RANDOM),
    ]


@pytest.fixture
def player_configs_6() -> list[PlayerConfig]:
    """Create configuration for 6 players.

    Returns:
        List of 6 PlayerConfig objects with random agents.
    """
    return [
        PlayerConfig(name="Alice", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Bob", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Carol", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Dave", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Eve", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Frank", agent_type=AgentType.RANDOM),
    ]


@pytest.fixture
def simple_engine(game_config: GameConfig) -> GameEngine:
    """Create a game engine with default configuration.

    Args:
        game_config: The game configuration to use.

    Returns:
        Initialized GameEngine instance.
    """
    return GameEngine(game_config, god_mode="random")


@pytest.fixture
def initialized_game(
    simple_engine: GameEngine,
    player_configs_4: list[PlayerConfig],
) -> GameEngine:
    """Create a fully initialized game ready to play.

    Args:
        simple_engine: The game engine to use.
        player_configs_4: Configuration for 4 players.

    Returns:
        GameEngine with initialized game state.
    """
    simple_engine.initialize_game(player_configs_4)
    return simple_engine


@pytest.fixture
def sample_player() -> Player:
    """Create a sample player for testing.

    Returns:
        Player with standard attributes.
    """
    return Player(
        id=uuid4(),
        name="TestPlayer",
        industry=Industry.LUMBER,
        wealth=10,
        role=Role.CITIZEN,
        agent_type=AgentType.RANDOM,
    )


@pytest.fixture
def random_agent() -> RandomAgent:
    """Create a random agent for testing.

    Returns:
        RandomAgent with fixed seed.
    """
    player_id = uuid4()
    return RandomAgent(
        player_id=player_id,
        name="TestAgent",
        config={"seed": 42, "pass_probability": 0.5, "accept_probability": 0.5},
    )


@pytest.fixture
def random_god() -> RandomGodAgent:
    """Create a random God agent for testing.

    Returns:
        RandomGodAgent with fixed seed.
    """
    return RandomGodAgent(config={"seed": 42})
