"""Integration tests for complete game execution.

These tests verify that full games can be played from start to finish
without errors, and that all victory conditions work correctly.
"""

import pytest

from society.agents.random_agent import RandomAgent
from society.core.engine import GameEngine
from society.core.models import AgentType, Phase, VictoryType
from society.core.state import GameConfig, PlayerConfig
from society.god.random_god import RandomGodAgent


class TestCompleteGames:
    """Test suite for complete game execution."""

    @pytest.mark.asyncio
    async def test_complete_game_random_agents(
        self,
        fast_game_config: GameConfig,
    ) -> None:
        """Test a complete game with random agents finishes successfully.

        This is the critical integration test that verifies the state machine
        works correctly from start to finish.
        """
        engine = GameEngine(fast_game_config, god_mode="random")

        player_configs = [
            PlayerConfig(name=f"Player{i}", agent_type=AgentType.RANDOM)
            for i in range(4)
        ]

        engine.initialize_game(player_configs)

        agents = {
            p.id: RandomAgent(p.id, p.name, {"seed": 100 + i})
            for i, p in enumerate(engine.state.players)
        }
        god_agent = RandomGodAgent({"seed": 42})

        max_iterations = 1000
        iterations = 0

        while not engine.state.is_terminal and iterations < max_iterations:
            iterations += 1

            if engine.state.phase == Phase.MARKET:
                available_events = engine.get_available_events()
                event = await god_agent.select_event(None, available_events)
                engine.apply_event(event)

            elif engine.state.phase == Phase.NEGOTIATION:
                for sub_round in range(engine.state.config.negotiation_rounds):
                    for player in engine.state.players:
                        pass

                engine.advance_negotiation()

            elif engine.state.phase == Phase.RESOLUTION:
                engine.execute_trades()
                victory = engine.check_victory()
                if victory:
                    break
                engine.state.phase = Phase.DECLARATION

            elif engine.state.phase == Phase.DECLARATION:
                has_declaration = False
                for player in engine.state.players:
                    if player.wealth >= engine.state.config.victory_threshold:
                        if engine.rng.random() < 0.8:
                            engine.handle_declaration(player.id)
                            has_declaration = True
                            break

                if has_declaration:
                    victory = engine.check_victory()
                    if victory:
                        break

                engine.advance_to_next_round()

            if engine.state.round > engine.state.config.max_rounds:
                break

        assert engine.state.round <= engine.state.config.max_rounds + 1
        assert iterations < max_iterations

    @pytest.mark.asyncio
    async def test_100_random_games(self) -> None:
        """Run 100 random games to completion to find state machine bugs.

        This is the Gate 1 validation test mentioned in the implementation plan.
        All games should complete without crashes or exceptions.
        """
        victories = {
            VictoryType.STANDARD: 0,
            VictoryType.HPV: 0,
            VictoryType.CHALLENGE: 0,
            VictoryType.COMMUNIST_UPSET: 0,
            None: 0,
        }

        for game_num in range(100):
            config = GameConfig(
                victory_threshold=25,
                god_reserve=15,
                negotiation_rounds=3,
                max_rounds=40,
                min_starting_wealth=6,
                max_starting_wealth=10,
                random_seed=game_num,
            )

            engine = GameEngine(config, god_mode="random")

            player_count = 4 if game_num % 2 == 0 else 5
            player_configs = [
                PlayerConfig(name=f"P{i}", agent_type=AgentType.RANDOM)
                for i in range(player_count)
            ]

            engine.initialize_game(player_configs)

            god_agent = RandomGodAgent({"seed": game_num})

            max_iterations = 2000
            iterations = 0

            try:
                while not engine.state.is_terminal and iterations < max_iterations:
                    iterations += 1

                    if engine.state.phase == Phase.MARKET:
                        available_events = engine.get_available_events()
                        event = await god_agent.select_event(None, available_events)
                        engine.apply_event(event)

                    elif engine.state.phase == Phase.NEGOTIATION:
                        engine.advance_negotiation()

                    elif engine.state.phase == Phase.RESOLUTION:
                        engine.execute_trades()

                        if engine.state.all_infected:
                            engine.check_victory()
                            break

                        engine.state.phase = Phase.DECLARATION

                    elif engine.state.phase == Phase.DECLARATION:
                        has_declaration = False
                        for player in engine.state.players:
                            if (
                                player.wealth >= engine.state.config.victory_threshold
                                and engine.rng.random() < 0.7
                            ):
                                engine.handle_declaration(player.id)
                                has_declaration = True
                                break

                        if has_declaration:
                            victory = engine.check_victory()
                            if victory:
                                break

                        engine.advance_to_next_round()

                    if engine.state.round > engine.state.config.max_rounds:
                        break

                victories[engine.state.victory_type] = (
                    victories.get(engine.state.victory_type, 0) + 1
                )

            except Exception as e:
                pytest.fail(
                    f"Game {game_num} crashed at iteration {iterations}, "
                    f"round {engine.state.round}, phase {engine.state.phase}: {e}"
                )

        total_completed = sum(victories.values())
        assert total_completed == 100, f"Only {total_completed}/100 games completed"

        terminal_games = sum(v for k, v in victories.items() if k is not None)
        print("\nGame outcomes across 100 games:")
        print(f"  Standard Victory: {victories.get(VictoryType.STANDARD, 0)}")
        print(f"  HPV Victory: {victories.get(VictoryType.HPV, 0)}")
        print(f"  Challenge Victory: {victories.get(VictoryType.CHALLENGE, 0)}")
        print(f"  Communist Upset: {victories.get(VictoryType.COMMUNIST_UPSET, 0)}")
        print(f"  Max rounds reached: {victories.get(None, 0)}")
        print(f"  Total terminal: {terminal_games}/100")

    def test_game_initialization(
        self,
        simple_engine: GameEngine,
        player_configs_4: list[PlayerConfig],
    ) -> None:
        """Test that game initializes correctly with valid state."""
        simple_engine.initialize_game(player_configs_4)

        assert len(simple_engine.state.players) == 4
        assert simple_engine.state.phase == Phase.MARKET
        assert simple_engine.state.round == 1

        hpv_carriers = [
            p for p in simple_engine.state.players if p.role.value == "hpv_carrier"
        ]
        communists = [
            p for p in simple_engine.state.players if p.role.value == "communist"
        ]

        assert len(hpv_carriers) == 1
        assert len(communists) == 1
        assert hpv_carriers[0].infected

        industries = [p.industry for p in simple_engine.state.players]
        assert len(set(industries)) == 4

        total_wealth = sum(p.wealth for p in simple_engine.state.players)
        assert (
            total_wealth + simple_engine.state.god.house_reserve
            == simple_engine.total_blocks
        )

    def test_block_conservation(
        self,
        initialized_game: GameEngine,
    ) -> None:
        """Test that blocks are conserved throughout the game."""
        initial_total = (
            sum(p.wealth for p in initialized_game.state.players)
            + initialized_game.state.god.house_reserve
        )

        available_events = initialized_game.get_available_events()
        event = available_events[0]
        initialized_game.apply_event(event)

        initialized_game.advance_negotiation()
        initialized_game.state.phase = Phase.RESOLUTION

        initialized_game.execute_trades()

        final_total = (
            sum(p.wealth for p in initialized_game.state.players)
            + initialized_game.state.god.house_reserve
        )

        assert initial_total == final_total

    def test_invalid_player_count(self, game_config: GameConfig) -> None:
        """Test that invalid player counts are rejected."""
        engine = GameEngine(game_config, god_mode="random")

        with pytest.raises(ValueError, match="requires 3-8 players"):
            engine.initialize_game(
                [PlayerConfig(name="Solo", agent_type=AgentType.RANDOM)]
            )

        with pytest.raises(ValueError, match="requires 3-8 players"):
            engine.initialize_game(
                [
                    PlayerConfig(name=f"P{i}", agent_type=AgentType.RANDOM)
                    for i in range(9)
                ]
            )
