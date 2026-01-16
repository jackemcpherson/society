"""Tests for Pydantic models and validation.

This module tests all data models, validation logic, and constraints
defined in the core package.
"""

from datetime import datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from society.core.models import Industry, Phase, Role
from society.core.state import (
    GameConfig,
    GameState,
    GodState,
    MarketEvent,
    Player,
    TradeOffer,
)
from society.core.validation import (
    check_block_conservation,
    is_communist_winner,
    validate_declaration,
    validate_trade_offer,
)


class TestModels:
    """Tests for Pydantic model validation."""

    def test_player_creation(self) -> None:
        """Test that Player model validates correctly."""
        from society.core.models import AgentType

        player = Player(
            id=uuid4(),
            name="Alice",
            industry=Industry.LUMBER,
            wealth=10,
            role=Role.CITIZEN,
            agent_type=AgentType.RANDOM,
        )

        assert player.wealth == 10
        assert player.role == Role.CITIZEN
        assert not player.infected
        assert not player.announced_hpv

    def test_player_negative_wealth_rejected(self) -> None:
        """Test that negative wealth is rejected."""
        from society.core.models import AgentType

        with pytest.raises(ValidationError):
            Player(
                id=uuid4(),
                name="Alice",
                industry=Industry.LUMBER,
                wealth=-5,
                role=Role.CITIZEN,
                agent_type=AgentType.RANDOM,
            )

    def test_trade_offer_creation(self) -> None:
        """Test TradeOffer model."""
        offer = TradeOffer(
            proposer_id=uuid4(),
            recipient_id=uuid4(),
            give=3,
            receive=2,
        )

        assert offer.give == 3
        assert offer.receive == 2
        assert offer.status == "pending"
        assert isinstance(offer.created_at, datetime)

    def test_trade_offer_invalid_status(self) -> None:
        """Test that invalid trade status is rejected."""
        with pytest.raises(ValidationError):
            TradeOffer(
                proposer_id=uuid4(),
                recipient_id=uuid4(),
                give=3,
                receive=2,
                status="invalid_status",
            )

    def test_market_event_creation(self) -> None:
        """Test MarketEvent model."""
        event = MarketEvent(
            id="test_event",
            target_industry=Industry.ELECTRICITY,
            demand_multiplier=2.5,
            house_allocation=4,
            description="Test event description",
        )

        assert event.target_industry == Industry.ELECTRICITY
        assert event.demand_multiplier == 2.5
        assert event.house_allocation == 4

    def test_game_config_defaults(self) -> None:
        """Test GameConfig uses correct defaults."""
        config = GameConfig()

        assert config.victory_threshold == 30
        assert config.god_reserve == 15
        assert config.negotiation_rounds == 3
        assert config.max_rounds == 50
        assert not config.enforce_target_trading
        assert not config.public_wealth
        assert config.hidden_house_allocation
        assert not config.infection_announced_on_spread

    def test_game_config_validation(self) -> None:
        """Test GameConfig constraint validation."""
        with pytest.raises(ValidationError):
            GameConfig(victory_threshold=15)

        with pytest.raises(ValidationError):
            GameConfig(victory_threshold=60)

        with pytest.raises(ValidationError):
            GameConfig(negotiation_rounds=0)

    def test_game_state_creation(self, game_config: GameConfig) -> None:
        """Test GameState initialization."""
        from society.core.models import GodMode

        state = GameState(
            config=game_config,
            god=GodState(mode=GodMode.RANDOM, house_reserve=15),
        )

        assert state.round == 1
        assert state.phase == Phase.SETUP
        assert state.player_count == 0
        assert not state.is_terminal
        assert state.victory_type is None

    def test_game_state_computed_properties(
        self,
        game_config: GameConfig,
        sample_player: Player,
    ) -> None:
        """Test GameState computed properties."""
        from society.core.models import GodMode

        state = GameState(
            config=game_config,
            god=GodState(mode=GodMode.RANDOM, house_reserve=15),
        )

        state.players.append(sample_player)
        assert state.player_count == 1
        assert not state.all_infected

        sample_player.infected = True
        assert state.all_infected

    def test_game_state_player_lookup(
        self,
        game_config: GameConfig,
        sample_player: Player,
    ) -> None:
        """Test GameState player lookup methods."""
        from society.core.models import GodMode

        state = GameState(
            config=game_config,
            god=GodState(mode=GodMode.RANDOM, house_reserve=15),
        )

        state.players.append(sample_player)

        found = state.get_player(sample_player.id)
        assert found is not None
        assert found.id == sample_player.id

        found_by_industry = state.get_player_by_industry(Industry.LUMBER)
        assert found_by_industry is not None
        assert found_by_industry.id == sample_player.id

        found_by_name = state.get_player_by_name("TestPlayer")
        assert found_by_name is not None
        assert found_by_name.id == sample_player.id

        not_found = state.get_player(uuid4())
        assert not_found is None


class TestValidation:
    """Tests for validation utilities."""

    def test_validate_trade_offer_success(
        self,
        sample_player: Player,
        game_config: GameConfig,
    ) -> None:
        """Test valid trade offer passes validation."""
        from society.core.models import AgentType

        recipient = Player(
            id=uuid4(),
            name="Bob",
            industry=Industry.ELECTRICITY,
            wealth=15,
            role=Role.CITIZEN,
            agent_type=AgentType.RANDOM,
        )

        offer = TradeOffer(
            proposer_id=sample_player.id,
            recipient_id=recipient.id,
            give=5,
            receive=3,
        )

        is_valid, error = validate_trade_offer(
            offer, sample_player, recipient, game_config
        )

        assert is_valid
        assert error is None

    def test_validate_trade_offer_insufficient_wealth(
        self,
        sample_player: Player,
        game_config: GameConfig,
    ) -> None:
        """Test trade offer fails when proposer has insufficient wealth."""
        from society.core.models import AgentType

        recipient = Player(
            id=uuid4(),
            name="Bob",
            industry=Industry.ELECTRICITY,
            wealth=15,
            role=Role.CITIZEN,
            agent_type=AgentType.RANDOM,
        )

        offer = TradeOffer(
            proposer_id=sample_player.id,
            recipient_id=recipient.id,
            give=20,
            receive=3,
        )

        is_valid, error = validate_trade_offer(
            offer, sample_player, recipient, game_config
        )

        assert not is_valid
        assert "cannot give" in error.lower()

    def test_validate_trade_offer_empty_trade(
        self,
        sample_player: Player,
        game_config: GameConfig,
    ) -> None:
        """Test that empty trades (0 blocks both ways) are rejected."""
        from society.core.models import AgentType

        recipient = Player(
            id=uuid4(),
            name="Bob",
            industry=Industry.ELECTRICITY,
            wealth=15,
            role=Role.CITIZEN,
            agent_type=AgentType.RANDOM,
        )

        offer = TradeOffer(
            proposer_id=sample_player.id,
            recipient_id=recipient.id,
            give=0,
            receive=0,
        )

        is_valid, error = validate_trade_offer(
            offer, sample_player, recipient, game_config
        )

        assert not is_valid
        assert "at least one block" in error.lower()

    def test_validate_trade_offer_gifts_disabled(
        self,
        sample_player: Player,
    ) -> None:
        """Test that one-sided transfers fail when gifts disabled."""
        from society.core.models import AgentType

        config = GameConfig(allow_gifts=False)

        recipient = Player(
            id=uuid4(),
            name="Bob",
            industry=Industry.ELECTRICITY,
            wealth=15,
            role=Role.CITIZEN,
            agent_type=AgentType.RANDOM,
        )

        offer = TradeOffer(
            proposer_id=sample_player.id,
            recipient_id=recipient.id,
            give=5,
            receive=0,
        )

        is_valid, error = validate_trade_offer(offer, sample_player, recipient, config)

        assert not is_valid
        assert "gifts" in error.lower() or "one-sided" in error.lower()

    def test_validate_declaration_success(self, sample_player: Player) -> None:
        """Test valid declaration passes validation."""
        sample_player.wealth = 30

        is_valid, error = validate_declaration(sample_player, 30)

        assert is_valid
        assert error is None

    def test_validate_declaration_insufficient_wealth(
        self, sample_player: Player
    ) -> None:
        """Test declaration fails with insufficient wealth."""
        sample_player.wealth = 25

        is_valid, error = validate_declaration(sample_player, 30)

        assert not is_valid
        assert "25" in error
        assert "30" in error

    def test_block_conservation(self, initialized_game) -> None:
        """Test block conservation checking."""
        total = initialized_game.total_blocks

        is_conserved = check_block_conservation(initialized_game.state, total)
        assert is_conserved

        initialized_game.state.players[0].wealth += 5
        is_conserved = check_block_conservation(initialized_game.state, total)
        assert not is_conserved

        initialized_game.state.players[0].wealth -= 5
        is_conserved = check_block_conservation(initialized_game.state, total)
        assert is_conserved

    def test_communist_winner_detection(self, initialized_game) -> None:
        """Test Communist victory detection."""
        communist = next(
            p for p in initialized_game.state.players if p.role == Role.COMMUNIST
        )

        for player in initialized_game.state.players:
            player.wealth = 10

        is_winner, winner = is_communist_winner(initialized_game.state)
        assert not is_winner

        communist.wealth = 5
        is_winner, winner = is_communist_winner(initialized_game.state)
        assert is_winner
        assert winner.id == communist.id

        other_player = next(
            p for p in initialized_game.state.players if p.role != Role.COMMUNIST
        )
        other_player.wealth = 5

        is_winner, winner = is_communist_winner(initialized_game.state)
        assert not is_winner
