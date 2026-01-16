"""Tests for the game engine and state machine.

This module tests the GameEngine class and all game logic including
phase transitions, trade execution, infection spreading, and victory conditions.
"""

from society.core.engine import GameEngine
from society.core.models import Phase, Role, VictoryType
from society.core.state import GameConfig, PlayerConfig


class TestGameEngine:
    """Tests for GameEngine initialization and basic operations."""

    def test_engine_creation(self, game_config: GameConfig) -> None:
        """Test that engine can be created with valid config."""
        engine = GameEngine(game_config, god_mode="random")

        assert engine.state.config == game_config
        assert engine.state.phase == Phase.SETUP
        assert len(engine.all_events) > 0

    def test_initialize_game_assigns_roles(
        self,
        simple_engine: GameEngine,
        player_configs_4: list[PlayerConfig],
    ) -> None:
        """Test that roles are assigned correctly during initialization."""
        simple_engine.initialize_game(player_configs_4)

        roles = [p.role for p in simple_engine.state.players]

        assert Role.HPV_CARRIER in roles
        assert Role.COMMUNIST in roles
        assert roles.count(Role.CITIZEN) == 2

    def test_initialize_game_assigns_unique_industries(
        self,
        simple_engine: GameEngine,
        player_configs_4: list[PlayerConfig],
    ) -> None:
        """Test that each player gets a unique industry."""
        simple_engine.initialize_game(player_configs_4)

        industries = [p.industry for p in simple_engine.state.players]

        assert len(industries) == len(set(industries))

    def test_initialize_game_infects_hpv_carrier(
        self,
        simple_engine: GameEngine,
        player_configs_4: list[PlayerConfig],
    ) -> None:
        """Test that HPV Carrier starts infected."""
        simple_engine.initialize_game(player_configs_4)

        hpv_carrier = next(
            p for p in simple_engine.state.players if p.role == Role.HPV_CARRIER
        )

        assert hpv_carrier.infected

        other_players = [
            p for p in simple_engine.state.players if p.role != Role.HPV_CARRIER
        ]
        for player in other_players:
            assert not player.infected

    def test_initialize_game_with_6_players(
        self,
        simple_engine: GameEngine,
        player_configs_6: list[PlayerConfig],
    ) -> None:
        """Test game initialization with 6 players."""
        simple_engine.initialize_game(player_configs_6)

        assert len(simple_engine.state.players) == 6

        industries = [p.industry for p in simple_engine.state.players]
        assert len(set(industries)) == 6


class TestPhaseTransitions:
    """Tests for game phase transitions."""

    def test_apply_event_transitions_to_negotiation(
        self,
        initialized_game: GameEngine,
    ) -> None:
        """Test that applying an event transitions to negotiation phase."""
        assert initialized_game.state.phase == Phase.MARKET

        events = initialized_game.get_available_events()
        event = events[0]

        initialized_game.apply_event(event)

        assert initialized_game.state.phase == Phase.NEGOTIATION
        assert initialized_game.state.current_event == event

    def test_advance_negotiation(self, initialized_game: GameEngine) -> None:
        """Test negotiation phase advancement."""
        events = initialized_game.get_available_events()
        initialized_game.apply_event(events[0])

        assert initialized_game.state.negotiation_sub_round == 0

        initialized_game.advance_negotiation()
        assert initialized_game.state.negotiation_sub_round == 1

        initialized_game.advance_negotiation()
        assert initialized_game.state.negotiation_sub_round == 2

        initialized_game.advance_negotiation()
        assert initialized_game.state.phase == Phase.RESOLUTION

    def test_advance_to_next_round(self, initialized_game: GameEngine) -> None:
        """Test advancing to next round resets state correctly."""
        events = initialized_game.get_available_events()
        initialized_game.apply_event(events[0])

        initialized_game.state.round = 5
        initialized_game.state.phase = Phase.DECLARATION
        initialized_game.state.current_declarant = initialized_game.state.players[0].id

        initialized_game.advance_to_next_round()

        assert initialized_game.state.round == 6
        assert initialized_game.state.phase == Phase.MARKET
        assert initialized_game.state.current_event is None
        assert initialized_game.state.current_declarant is None
        assert initialized_game.state.negotiation_sub_round == 0


class TestTradeExecution:
    """Tests for trade proposal and execution."""

    def test_propose_valid_trade(self, initialized_game: GameEngine) -> None:
        """Test proposing a valid trade offer."""
        player1 = initialized_game.state.players[0]
        player2 = initialized_game.state.players[1]

        success, error, offer = initialized_game.propose_trade(
            proposer_id=player1.id,
            recipient_id=player2.id,
            give=2,
            receive=1,
        )

        assert success
        assert error is None
        assert offer is not None
        assert offer in initialized_game.state.pending_offers

    def test_propose_trade_insufficient_wealth(
        self, initialized_game: GameEngine
    ) -> None:
        """Test that trade with insufficient wealth is rejected."""
        player1 = initialized_game.state.players[0]
        player2 = initialized_game.state.players[1]

        initial_wealth = player1.wealth

        success, error, offer = initialized_game.propose_trade(
            proposer_id=player1.id,
            recipient_id=player2.id,
            give=initial_wealth + 10,
            receive=1,
        )

        assert not success
        assert error is not None
        assert offer is None

    def test_respond_to_offer_accept(self, initialized_game: GameEngine) -> None:
        """Test accepting a trade offer."""
        player1 = initialized_game.state.players[0]
        player2 = initialized_game.state.players[1]

        _, _, offer = initialized_game.propose_trade(
            proposer_id=player1.id,
            recipient_id=player2.id,
            give=2,
            receive=1,
        )

        success, error = initialized_game.respond_to_offer(offer.id, "accept")

        assert success
        assert error is None
        assert offer in initialized_game.state.accepted_offers
        assert offer not in initialized_game.state.pending_offers

    def test_respond_to_offer_reject(self, initialized_game: GameEngine) -> None:
        """Test rejecting a trade offer."""
        player1 = initialized_game.state.players[0]
        player2 = initialized_game.state.players[1]

        _, _, offer = initialized_game.propose_trade(
            proposer_id=player1.id,
            recipient_id=player2.id,
            give=2,
            receive=1,
        )

        success, error = initialized_game.respond_to_offer(offer.id, "reject")

        assert success
        assert error is None
        assert offer not in initialized_game.state.accepted_offers
        assert offer not in initialized_game.state.pending_offers
        assert offer.status == "rejected"

    def test_execute_trades_updates_wealth(self, initialized_game: GameEngine) -> None:
        """Test that executing trades updates player wealth correctly."""
        events = initialized_game.get_available_events()
        initialized_game.apply_event(events[0])
        initialized_game.state.phase = Phase.RESOLUTION

        player1 = initialized_game.state.players[0]
        player2 = initialized_game.state.players[1]

        initial_wealth_1 = player1.wealth
        initial_wealth_2 = player2.wealth

        _, _, offer = initialized_game.propose_trade(
            proposer_id=player1.id,
            recipient_id=player2.id,
            give=3,
            receive=2,
        )

        initialized_game.respond_to_offer(offer.id, "accept")

        initialized_game.execute_trades()

        assert player1.wealth == initial_wealth_1 - 3 + 2
        assert player2.wealth == initial_wealth_2 + 3 - 2

    def test_execute_trades_conserves_blocks(
        self, initialized_game: GameEngine
    ) -> None:
        """Test that executing trades conserves total blocks."""
        events = initialized_game.get_available_events()
        initialized_game.apply_event(events[0])
        initialized_game.state.phase = Phase.RESOLUTION

        player1 = initialized_game.state.players[0]
        player2 = initialized_game.state.players[1]

        _, _, offer = initialized_game.propose_trade(
            proposer_id=player1.id,
            recipient_id=player2.id,
            give=3,
            receive=2,
        )

        initialized_game.respond_to_offer(offer.id, "accept")

        total_before = (
            sum(p.wealth for p in initialized_game.state.players)
            + initialized_game.state.god.house_reserve
        )

        initialized_game.execute_trades()

        total_after = (
            sum(p.wealth for p in initialized_game.state.players)
            + initialized_game.state.god.house_reserve
        )

        assert total_before == total_after


class TestInfectionMechanics:
    """Tests for HPV infection spreading."""

    def test_infection_spreads_through_trade(
        self, initialized_game: GameEngine
    ) -> None:
        """Test that infection spreads when infected player trades."""
        events = initialized_game.get_available_events()
        initialized_game.apply_event(events[0])
        initialized_game.state.phase = Phase.RESOLUTION

        hpv_carrier = next(
            p for p in initialized_game.state.players if p.role == Role.HPV_CARRIER
        )
        healthy_player = next(
            p for p in initialized_game.state.players if not p.infected
        )

        assert hpv_carrier.infected
        assert not healthy_player.infected

        _, _, offer = initialized_game.propose_trade(
            proposer_id=hpv_carrier.id,
            recipient_id=healthy_player.id,
            give=1,
            receive=1,
        )

        initialized_game.respond_to_offer(offer.id, "accept")
        initialized_game.execute_trades()

        assert healthy_player.infected

    def test_infection_bidirectional(self, initialized_game: GameEngine) -> None:
        """Test that infection spreads in both directions of a trade."""
        events = initialized_game.get_available_events()
        initialized_game.apply_event(events[0])
        initialized_game.state.phase = Phase.RESOLUTION

        hpv_carrier = next(
            p for p in initialized_game.state.players if p.role == Role.HPV_CARRIER
        )
        healthy_player = next(
            p for p in initialized_game.state.players if not p.infected
        )

        _, _, offer = initialized_game.propose_trade(
            proposer_id=healthy_player.id,
            recipient_id=hpv_carrier.id,
            give=1,
            receive=1,
        )

        initialized_game.respond_to_offer(offer.id, "accept")
        initialized_game.execute_trades()

        assert healthy_player.infected


class TestVictoryConditions:
    """Tests for all victory condition checking."""

    def test_hpv_victory_when_all_infected(self, initialized_game: GameEngine) -> None:
        """Test that HPV victory triggers when all players infected."""
        for player in initialized_game.state.players:
            player.infected = True

        victory = initialized_game.check_victory()

        assert victory == VictoryType.HPV
        assert initialized_game.state.is_terminal
        assert initialized_game.state.victory_type == VictoryType.HPV

    def test_standard_victory_with_sufficient_wealth(
        self, initialized_game: GameEngine
    ) -> None:
        """Test standard victory when player declares with enough wealth."""
        player = initialized_game.state.players[0]
        player.wealth = 30

        initialized_game.state.phase = Phase.DECLARATION
        initialized_game.handle_declaration(player.id)

        victory = initialized_game.check_victory()

        assert victory == VictoryType.STANDARD
        assert initialized_game.state.is_terminal

    def test_declaration_fails_without_sufficient_wealth(
        self, initialized_game: GameEngine
    ) -> None:
        """Test that declaration with insufficient wealth is penalized."""
        player = initialized_game.state.players[0]
        player.wealth = 25

        initialized_game.state.phase = Phase.DECLARATION
        initialized_game.handle_declaration(player.id)

        victory = initialized_game.check_victory()

        assert victory is None
        assert not initialized_game.state.is_terminal
        assert player.wealth == 20

    def test_challenge_victory(self, initialized_game: GameEngine) -> None:
        """Test that successful challenge results in challenger victory."""
        declarant = initialized_game.state.players[0]
        challenger = initialized_game.state.players[1]

        declarant.wealth = 25

        initialized_game.state.phase = Phase.DECLARATION
        initialized_game.handle_declaration(declarant.id)

        initialized_game.state.phase = Phase.CHALLENGE_PENDING
        initialized_game.handle_challenge(challenger.id)

        victory = initialized_game.check_victory()

        assert victory == VictoryType.CHALLENGE
        assert initialized_game.state.is_terminal
        assert challenger.id in initialized_game.state.winners

    def test_communist_victory_with_minimum_wealth(
        self, initialized_game: GameEngine
    ) -> None:
        """Test Communist victory when having strictly minimum wealth."""
        communist = next(
            p for p in initialized_game.state.players if p.role == Role.COMMUNIST
        )
        winner = next(
            p for p in initialized_game.state.players if p.role != Role.COMMUNIST
        )

        winner.wealth = 30
        communist.wealth = 5

        for p in initialized_game.state.players:
            if p.id != winner.id and p.id != communist.id:
                p.wealth = 10

        initialized_game.state.phase = Phase.DECLARATION
        initialized_game.handle_declaration(winner.id)

        victory = initialized_game.check_victory()

        assert victory == VictoryType.COMMUNIST_UPSET
        assert initialized_game.state.is_terminal
        assert communist.id in initialized_game.state.winners

    def test_communist_doesnt_win_when_tied(self, initialized_game: GameEngine) -> None:
        """Test that Communist doesn't win when tied for minimum."""
        communist = next(
            p for p in initialized_game.state.players if p.role == Role.COMMUNIST
        )
        winner = next(
            p
            for p in initialized_game.state.players
            if p.role != Role.COMMUNIST and p.role != Role.HPV_CARRIER
        )

        winner.wealth = 30
        communist.wealth = 5

        other_player = next(
            p
            for p in initialized_game.state.players
            if p.id != winner.id and p.id != communist.id
        )
        other_player.wealth = 5

        initialized_game.state.phase = Phase.DECLARATION
        initialized_game.handle_declaration(winner.id)

        victory = initialized_game.check_victory()

        assert victory == VictoryType.STANDARD
        assert winner.id in initialized_game.state.winners
        assert communist.id not in initialized_game.state.winners


class TestHouseBlockAllocation:
    """Tests for God's house block allocation."""

    def test_allocate_house_blocks_to_target(
        self, initialized_game: GameEngine
    ) -> None:
        """Test that house blocks are allocated to target industry player."""
        events = initialized_game.get_available_events()
        event = events[0]

        target_player = initialized_game.state.get_player_by_industry(
            event.target_industry
        )

        initial_wealth = target_player.wealth
        initial_reserve = initialized_game.state.god.house_reserve

        initialized_game.apply_event(event)
        initialized_game.state.phase = Phase.RESOLUTION
        initialized_game.execute_trades()

        expected_wealth = initial_wealth + event.house_allocation
        expected_reserve = initial_reserve - event.house_allocation

        assert target_player.wealth == expected_wealth
        assert initialized_game.state.god.house_reserve == expected_reserve
