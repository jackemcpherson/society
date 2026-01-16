"""Main UI renderer for the Society game.

This module provides the GameRenderer class which orchestrates terminal UI
rendering using Rich, managing different views for players and God.
"""

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.text import Text

from society.core.models import Phase
from society.core.state import GameState, Player
from society.ui.components import (
    create_action_log_table,
    create_info_box,
    create_title_panel,
)
from society.ui.layouts import (
    create_god_view_layout,
    create_negotiation_view_layout,
    create_player_view_layout,
    create_setup_view_layout,
    create_terminal_view_layout,
)
from society.ui.themes import SOCIETY_THEME


class GameRenderer:
    """Main renderer for Society game UI.

    Provides methods for rendering game state to the terminal using Rich,
    with support for different player perspectives and game phases.

    Attributes:
        console: Rich console instance for output.
        live: Optional Live display context.
    """

    def __init__(self, console: Console | None = None) -> None:
        """Initialize the game renderer.

        Args:
            console: Optional Rich Console instance. Creates new one if None.
        """
        self.console = console or Console(theme=SOCIETY_THEME)
        self.live: Live | None = None

    def render_state(
        self,
        state: GameState,
        perspective: str = "god",
        player: Player | None = None,
    ) -> None:
        """Render the current game state from a specific perspective.

        Args:
            state: Current game state to render.
            perspective: View type - "god", "player", or "spectator".
            player: Player object if perspective is "player".
        """
        if perspective == "god":
            layout = create_god_view_layout(state)
        elif perspective == "player" and player:
            if state.phase == Phase.NEGOTIATION:
                layout = create_negotiation_view_layout(state, player)
            else:
                layout = create_player_view_layout(state, player, show_role=True)
        elif state.phase == Phase.SETUP:
            layout = create_setup_view_layout(state)
        elif state.phase == Phase.TERMINAL and state.victory_type:
            winner_names = [p.name for p in state.players if p.id in state.winners] + (
                ["God"] if state.victory_type else []
            )
            layout = create_terminal_view_layout(
                state,
                state.victory_type.value if state.victory_type else "unknown",
                winner_names,
            )
        else:
            layout = create_god_view_layout(state)

        if self.live:
            self.live.update(layout)
        else:
            self.console.print(layout)

    def render_player_view(self, state: GameState, player: Player) -> None:
        """Render a player-specific view of the game.

        Args:
            state: Current game state.
            player: Player whose view to render.
        """
        self.render_state(state, perspective="player", player=player)

    def render_god_view(self, state: GameState) -> None:
        """Render God's view with complete information.

        Args:
            state: Current game state.
        """
        self.render_state(state, perspective="god")

    def render_setup(self, state: GameState) -> None:
        """Render the setup phase screen.

        Args:
            state: Game state during setup.
        """
        layout = create_setup_view_layout(state)
        self.console.print(layout)

    def render_terminal(
        self, state: GameState, victory_type: str, winners: list[str]
    ) -> None:
        """Render the game end screen.

        Args:
            state: Final game state.
            victory_type: Type of victory achieved.
            winners: List of winner names.
        """
        layout = create_terminal_view_layout(state, victory_type, winners)
        self.console.print(layout)

    def render_message(
        self,
        message: str,
        title: str = "Info",
        style: str = "info",
        clear: bool = False,
    ) -> None:
        """Render a simple message box.

        Args:
            message: Message text to display.
            title: Box title.
            style: Style name from UI_STYLES.
            clear: Whether to clear screen first.
        """
        if clear:
            self.console.clear()

        panel = create_info_box(message, title, style)
        self.console.print(panel)

    def render_prompt(self, prompt_text: str, style: str = "info") -> None:
        """Render a prompt for user input.

        Args:
            prompt_text: Prompt text to display.
            style: Style name from UI_STYLES.
        """
        from society.ui.themes import UI_STYLES

        text = Text(prompt_text, style=UI_STYLES.get(style, UI_STYLES["info"]))
        self.console.print(text, end=" ")

    def render_action_history(
        self, state: GameState, limit: int = 20, clear: bool = True
    ) -> None:
        """Render the action history log.

        Args:
            state: Current game state.
            limit: Maximum number of actions to display.
            clear: Whether to clear screen first.
        """
        if clear:
            self.console.clear()

        title = create_title_panel("Action History", f"Round {state.round}")
        self.console.print(title)

        player_names = {p.id: p.name for p in state.players}
        table = create_action_log_table(state.action_history, limit, player_names)
        self.console.print(table)

    def clear(self) -> None:
        """Clear the console screen."""
        self.console.clear()

    def print(self, text: str, style: str | None = None) -> None:
        """Print text to console with optional styling.

        Args:
            text: Text to print.
            style: Optional Rich style string.
        """
        if style:
            self.console.print(text, style=style)
        else:
            self.console.print(text)

    def rule(self, title: str = "", style: str = "bright_white") -> None:
        """Print a horizontal rule with optional title.

        Args:
            title: Optional title for the rule.
            style: Style for the rule.
        """
        self.console.rule(title, style=style)

    def start_live(self) -> None:
        """Start live rendering mode for real-time updates."""
        if not self.live:
            self.live = Live(console=self.console, auto_refresh=True)
            self.live.start()

    def stop_live(self) -> None:
        """Stop live rendering mode."""
        if self.live:
            self.live.stop()
            self.live = None

    def render_welcome(self) -> None:
        """Render the game welcome screen."""
        self.clear()

        welcome_text = """
[bold bright_white]SOCIETY[/bold bright_white]
[dim]A game of economics, deception, and papillomaviruses[/dim]

[bright_cyan]Game Overview:[/bright_cyan]
• Accumulate [yellow]30 blocks[/yellow] to declare victory
• Trade with other players during negotiation phases
• Beware: [bright_red]HPV spreads through trading[/bright_red]
• Hidden roles create asymmetric objectives
• [bright_magenta]God always wins[/bright_magenta]

[bright_yellow]Victory Conditions:[/bright_yellow]
1. [bright_red]HPV Victory[/bright_red] - All players infected
2. [bright_green]Standard Victory[/bright_green] - Reach 30 blocks and declare
3. [bright_blue]Challenge Victory[/bright_blue] - Successfully challenge false declaration
4. [bright_yellow]Communist Upset[/bright_yellow] - Have minimum wealth when game ends

[dim]Press Enter to begin...[/dim]
"""

        panel = Panel(
            welcome_text,
            border_style="bright_magenta",
            title="[bold]Welcome to Society[/bold]",
        )
        self.console.print(panel)

    def render_phase_transition(
        self, from_phase: Phase, to_phase: Phase, round_num: int
    ) -> None:
        """Render a phase transition animation.

        Args:
            from_phase: Phase being left.
            to_phase: Phase being entered.
            round_num: Current round number.
        """
        from society.ui.themes import get_phase_color

        self.rule(f"Round {round_num}", style="bright_white")

        from_color = get_phase_color(from_phase.value)
        to_color = get_phase_color(to_phase.value)

        from_text = Text(from_phase.value.replace("_", " ").upper(), style=from_color)
        to_text = Text(to_phase.value.replace("_", " ").upper(), style=to_color)

        transition = Text.assemble(from_text, Text(" → ", style="dim white"), to_text)

        self.console.print(transition, justify="center")
        self.rule(style="bright_white")

    def render_trade_summary(
        self,
        proposer_name: str,
        recipient_name: str,
        give: int,
        receive: int,
        status: str = "proposed",
    ) -> None:
        """Render a summary of a trade offer.

        Args:
            proposer_name: Name of player proposing.
            recipient_name: Name of player receiving offer.
            give: Blocks being given by proposer.
            receive: Blocks being received by proposer.
            status: Trade status (proposed, accepted, rejected).
        """
        from society.ui.themes import UI_STYLES, format_blocks

        status_style = {
            "proposed": UI_STYLES["info"],
            "accepted": UI_STYLES["success"],
            "rejected": UI_STYLES["error"],
            "countered": UI_STYLES["warning"],
        }.get(status, UI_STYLES["info"])

        trade_text = Text.assemble(
            (proposer_name, "bright_white"),
            (" gives ", "dim white"),
            (format_blocks(give), "bright_red"),
            (" to ", "dim white"),
            (recipient_name, "bright_white"),
            (" for ", "dim white"),
            (format_blocks(receive), "bright_green"),
            (" - ", "dim white"),
            (status.upper(), status_style),
        )

        self.console.print(trade_text)
