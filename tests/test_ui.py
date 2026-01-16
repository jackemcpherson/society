"""Tests for UI rendering components.

This module tests the UI components, layouts, and renderer to ensure
they correctly display game state without errors.
"""

from io import StringIO

import pytest
from rich.console import Console

from society.core.engine import GameEngine
from society.core.models import AgentType
from society.core.state import GameConfig, PlayerConfig
from society.ui import GameRenderer
from society.ui.components import (
    create_game_status_panel,
    create_market_event_panel,
    create_phase_banner,
    create_player_info_panel,
    create_title_panel,
    create_victory_panel,
    create_wealth_table,
)
from society.ui.layouts import (
    create_god_view_layout,
    create_player_view_layout,
    create_setup_view_layout,
)
from society.ui.themes import SOCIETY_THEME, format_blocks, get_phase_color


@pytest.fixture
def sample_game_state():
    """Create a sample game state for testing UI components."""
    config = GameConfig(random_seed=42)
    engine = GameEngine(config, god_mode="random")

    players = [
        PlayerConfig(name=f"Player{i}", agent_type=AgentType.RANDOM) for i in range(4)
    ]

    engine.initialize_game(players)
    return engine.state


@pytest.fixture
def test_console():
    """Create a test console for rendering."""
    return Console(file=StringIO(), theme=SOCIETY_THEME, force_terminal=True)


class TestThemes:
    """Test theme and styling functions."""

    def test_format_blocks(self):
        """Test block formatting."""
        result = format_blocks(10)
        assert "10" in result
        assert "▪" in result

    def test_get_phase_color(self):
        """Test phase color retrieval."""
        color = get_phase_color("market")
        assert isinstance(color, str)
        assert len(color) > 0


class TestComponents:
    """Test UI component creation."""

    def test_create_title_panel(self):
        """Test title panel creation."""
        panel = create_title_panel("Test Title", "Test Subtitle")
        assert panel is not None

    def test_create_player_info_panel(self, sample_game_state):
        """Test player info panel creation."""
        player = sample_game_state.players[0]
        panel = create_player_info_panel(player, show_role=True)
        assert panel is not None

    def test_create_phase_banner(self, sample_game_state):
        """Test phase banner creation."""
        banner = create_phase_banner(sample_game_state.phase, sample_game_state.round)
        assert banner is not None

    def test_create_game_status_panel(self, sample_game_state):
        """Test game status panel creation."""
        panel = create_game_status_panel(sample_game_state)
        assert panel is not None

    def test_create_wealth_table(self, sample_game_state):
        """Test wealth table creation."""
        table = create_wealth_table(sample_game_state.players, show_all=True)
        assert table is not None

    def test_create_market_event_panel(self, sample_game_state):
        """Test market event panel creation."""
        from society.core.events import load_events

        events = load_events()
        event = events[0]

        panel = create_market_event_panel(event, hide_allocation=True)
        assert panel is not None

    def test_create_victory_panel(self):
        """Test victory panel creation."""
        panel = create_victory_panel("standard", ["Player1", "God"])
        assert panel is not None


class TestLayouts:
    """Test layout creation."""

    def test_create_setup_view_layout(self, sample_game_state):
        """Test setup view layout creation."""
        layout = create_setup_view_layout(sample_game_state)
        assert layout is not None

    def test_create_player_view_layout(self, sample_game_state):
        """Test player view layout creation."""
        player = sample_game_state.players[0]
        layout = create_player_view_layout(sample_game_state, player, show_role=True)
        assert layout is not None

    def test_create_god_view_layout(self, sample_game_state):
        """Test god view layout creation."""
        layout = create_god_view_layout(sample_game_state)
        assert layout is not None


class TestRenderer:
    """Test the GameRenderer class."""

    def test_renderer_init(self, test_console):
        """Test renderer initialization."""
        renderer = GameRenderer(console=test_console)
        assert renderer.console is not None
        assert renderer.live is None

    def test_render_welcome(self, test_console):
        """Test welcome screen rendering."""
        renderer = GameRenderer(console=test_console)
        renderer.render_welcome()

    def test_render_message(self, test_console):
        """Test message rendering."""
        renderer = GameRenderer(console=test_console)
        renderer.render_message("Test message", title="Test", style="info")

    def test_render_state_god_view(self, sample_game_state, test_console):
        """Test rendering god view."""
        renderer = GameRenderer(console=test_console)
        renderer.render_god_view(sample_game_state)

    def test_render_state_player_view(self, sample_game_state, test_console):
        """Test rendering player view."""
        renderer = GameRenderer(console=test_console)
        player = sample_game_state.players[0]
        renderer.render_player_view(sample_game_state, player)

    def test_render_setup(self, sample_game_state, test_console):
        """Test rendering setup phase."""
        renderer = GameRenderer(console=test_console)
        renderer.render_setup(sample_game_state)

    def test_render_phase_transition(self, sample_game_state, test_console):
        """Test rendering phase transitions."""
        from society.core.models import Phase

        renderer = GameRenderer(console=test_console)
        renderer.render_phase_transition(Phase.MARKET, Phase.NEGOTIATION, 1)

    def test_render_trade_summary(self, test_console):
        """Test rendering trade summary."""
        renderer = GameRenderer(console=test_console)
        renderer.render_trade_summary("Alice", "Bob", 5, 3, "accepted")

    def test_clear(self, test_console):
        """Test console clearing."""
        renderer = GameRenderer(console=test_console)
        renderer.clear()

    def test_print(self, test_console):
        """Test console printing."""
        renderer = GameRenderer(console=test_console)
        renderer.print("Test output", style="bright_white")

    def test_rule(self, test_console):
        """Test horizontal rule rendering."""
        renderer = GameRenderer(console=test_console)
        renderer.rule("Test Rule", style="bright_white")


class TestRendererWithGameFlow:
    """Test renderer with actual game flow."""

    @pytest.mark.asyncio
    async def test_render_complete_game(self, test_console):
        """Test rendering throughout a complete game."""
        from society.core.models import Phase
        from society.god.random_god import RandomGodAgent

        config = GameConfig(random_seed=42, max_rounds=10)
        engine = GameEngine(config, god_mode="random")

        players = [
            PlayerConfig(name=f"Player{i}", agent_type=AgentType.RANDOM)
            for i in range(4)
        ]

        engine.initialize_game(players)

        renderer = GameRenderer(console=test_console)

        renderer.render_setup(engine.state)

        god_agent = RandomGodAgent({"seed": 42})

        for _ in range(3):
            if engine.state.is_terminal:
                break

            renderer.render_god_view(engine.state)

            if engine.state.phase == Phase.MARKET:
                available_events = engine.get_available_events()
                event = await god_agent.select_event(None, available_events)
                engine.apply_event(event)

            elif engine.state.phase == Phase.NEGOTIATION:
                engine.advance_negotiation()

            elif engine.state.phase == Phase.RESOLUTION:
                engine.execute_trades()
                engine.state.phase = Phase.DECLARATION

            elif engine.state.phase == Phase.DECLARATION:
                engine.state.round += 1
                engine.state.phase = Phase.MARKET

            renderer.render_god_view(engine.state)

        assert True


class TestUIIntegration:
    """Integration tests for UI components."""

    def test_all_phases_render(self, test_console):
        """Test that all game phases can be rendered."""
        from society.core.models import Phase

        config = GameConfig(random_seed=42)
        engine = GameEngine(config, god_mode="random")

        players = [
            PlayerConfig(name=f"Player{i}", agent_type=AgentType.RANDOM)
            for i in range(4)
        ]

        engine.initialize_game(players)
        renderer = GameRenderer(console=test_console)

        for phase in Phase:
            if phase != Phase.TERMINAL:
                engine.state.phase = phase
                renderer.render_god_view(engine.state)

    def test_render_with_trades(self, sample_game_state, test_console):
        """Test rendering with active trade offers."""

        from society.core.state import TradeOffer

        renderer = GameRenderer(console=test_console)

        offer = TradeOffer(
            proposer_id=sample_game_state.players[0].id,
            recipient_id=sample_game_state.players[1].id,
            give=5,
            receive=3,
        )
        sample_game_state.pending_offers.append(offer)

        renderer.render_god_view(sample_game_state)
        assert True

    def test_render_terminal_state(self, sample_game_state, test_console):
        """Test rendering terminal game state."""
        from society.core.models import Phase, VictoryType

        sample_game_state.is_terminal = True
        sample_game_state.phase = Phase.TERMINAL
        sample_game_state.victory_type = VictoryType.STANDARD
        sample_game_state.winners = [sample_game_state.players[0].id]

        renderer = GameRenderer(console=test_console)
        renderer.render_terminal(
            sample_game_state, "standard", [sample_game_state.players[0].name, "God"]
        )
        assert True
