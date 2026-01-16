"""Layout management for the Society game UI.

This module provides functions for arranging UI components into cohesive
screen layouts for different game phases and player perspectives.
"""

from rich.columns import Columns
from rich.console import Group
from rich.layout import Layout
from rich.panel import Panel

from society.core.models import Phase
from society.core.state import GameState, Player
from society.ui.components import (
    create_action_log_table,
    create_game_status_panel,
    create_market_event_panel,
    create_phase_banner,
    create_player_info_panel,
    create_trade_offer_table,
    create_wealth_table,
)


def create_main_layout() -> Layout:
    """Create the main game screen layout.

    Returns:
        Rich Layout with header, body, and footer sections.
    """
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=5),
        Layout(name="body"),
        Layout(name="footer", size=8),
    )
    return layout


def create_player_view_layout(
    state: GameState, player: Player, show_role: bool = True
) -> Layout:
    """Create a player-specific view layout.

    Args:
        state: Current game state.
        player: The player whose view to render.
        show_role: Whether to show the player's secret role.

    Returns:
        Rich Layout with player-specific information.
    """
    layout = create_main_layout()

    layout["header"].update(create_phase_banner(state.phase, state.round))

    player_names = {p.id: p.name for p in state.players}

    body_layout = Layout()
    body_layout.split_row(
        Layout(name="left", ratio=1),
        Layout(name="center", ratio=2),
        Layout(name="right", ratio=1),
    )

    left_content = Group(
        create_player_info_panel(player, show_role=show_role),
        create_game_status_panel(state),
    )
    body_layout["left"].update(left_content)

    center_content = []
    if state.current_event:
        center_content.append(
            create_market_event_panel(
                state.current_event,
                hide_allocation=state.config.hidden_house_allocation,
            )
        )

    if state.phase == Phase.NEGOTIATION and (
        state.pending_offers or state.accepted_offers
    ):
        all_offers = state.pending_offers + state.accepted_offers
        if all_offers:
            center_content.append(create_trade_offer_table(all_offers, player_names))

    if center_content:
        body_layout["center"].update(Group(*center_content))

    other_players = [p for p in state.players if p.id != player.id]
    if other_players:
        body_layout["right"].update(
            create_wealth_table(other_players, show_all=state.config.public_wealth)
        )

    layout["body"].update(body_layout)

    if state.action_history:
        layout["footer"].update(
            create_action_log_table(
                state.action_history, limit=5, player_names=player_names
            )
        )

    return layout


def create_god_view_layout(state: GameState) -> Layout:
    """Create a God's-eye view layout with full information.

    Args:
        state: Current game state.

    Returns:
        Rich Layout with complete game information.
    """
    layout = create_main_layout()

    layout["header"].update(create_phase_banner(state.phase, state.round))

    body_layout = Layout()
    body_layout.split_row(
        Layout(name="left", ratio=1),
        Layout(name="center", ratio=2),
    )

    left_content = Group(
        create_game_status_panel(state),
        create_wealth_table(state.players, show_all=True),
    )
    body_layout["left"].update(left_content)

    center_content = []
    if state.current_event:
        center_content.append(
            create_market_event_panel(state.current_event, hide_allocation=False)
        )

    player_names = {p.id: p.name for p in state.players}
    if state.pending_offers or state.accepted_offers:
        all_offers = state.pending_offers + state.accepted_offers
        if all_offers:
            center_content.append(create_trade_offer_table(all_offers, player_names))

    if center_content:
        body_layout["center"].update(Group(*center_content))

    layout["body"].update(body_layout)

    if state.action_history:
        layout["footer"].update(
            create_action_log_table(
                state.action_history, limit=5, player_names=player_names
            )
        )

    return layout


def create_player_grid_layout(players: list[Player], columns: int = 2) -> Columns:
    """Create a grid layout of player info panels.

    Args:
        players: List of players to display.
        columns: Number of columns in the grid.

    Returns:
        Rich Columns with player panels.
    """
    panels = [create_player_info_panel(p, show_role=False) for p in players]
    return Columns(panels, equal=True, expand=True)


def create_setup_view_layout(state: GameState) -> Layout:
    """Create a layout for the setup phase.

    Args:
        state: Current game state.

    Returns:
        Rich Layout for setup phase.
    """
    layout = create_main_layout()

    title_panel = Panel(
        "[bold bright_white]SOCIETY[/bold bright_white]\n"
        "[dim]A game of economics, deception, and papillomaviruses[/dim]",
        border_style="bright_magenta",
    )
    layout["header"].update(title_panel)

    status_panel = create_game_status_panel(state)
    player_grid = create_player_grid_layout(state.players, columns=2)

    layout["body"].update(Group(status_panel, player_grid))

    footer_text = Panel(
        "[dim]Initializing game... Players and roles assigned.[/dim]",
        border_style="dim white",
    )
    layout["footer"].update(footer_text)

    return layout


def create_terminal_view_layout(
    state: GameState, victory_type: str, winners: list[str]
) -> Layout:
    """Create a layout for the terminal game state.

    Args:
        state: Final game state.
        victory_type: Type of victory achieved.
        winners: List of winner names.

    Returns:
        Rich Layout announcing game end.
    """
    layout = create_main_layout()

    from society.ui.components import create_victory_panel

    victory_panel = create_victory_panel(victory_type, winners)
    layout["header"].update(victory_panel)

    final_wealth = create_wealth_table(state.players, show_all=True)

    player_panels = []
    for player in state.players:
        player_panels.append(create_player_info_panel(player, show_role=True))

    player_grid = Columns(player_panels, equal=True, expand=True)

    layout["body"].update(Group(final_wealth, player_grid))

    player_names = {p.id: p.name for p in state.players}
    if state.action_history:
        layout["footer"].update(
            create_action_log_table(
                state.action_history, limit=10, player_names=player_names
            )
        )

    return layout


def create_negotiation_view_layout(state: GameState, current_player: Player) -> Layout:
    """Create a layout optimized for the negotiation phase.

    Args:
        state: Current game state.
        current_player: Player whose turn it is.

    Returns:
        Rich Layout for negotiation phase.
    """
    layout = create_main_layout()

    layout["header"].update(create_phase_banner(state.phase, state.round))

    body_layout = Layout()
    body_layout.split_column(
        Layout(name="top", size=12),
        Layout(name="middle"),
        Layout(name="bottom", size=10),
    )

    top_content = Group(
        create_player_info_panel(current_player, show_role=True),
    )

    if state.current_event:
        top_content = Group(
            top_content,
            create_market_event_panel(
                state.current_event,
                hide_allocation=state.config.hidden_house_allocation,
            ),
        )

    body_layout["top"].update(top_content)

    player_names = {p.id: p.name for p in state.players}
    if state.pending_offers:
        incoming = [
            o for o in state.pending_offers if o.recipient_id == current_player.id
        ]
        outgoing = [
            o for o in state.pending_offers if o.proposer_id == current_player.id
        ]

        middle_content = []
        if incoming:
            middle_content.append(
                Panel(
                    create_trade_offer_table(incoming, player_names),
                    title="[bold]Incoming Offers[/bold]",
                    border_style="bright_green",
                )
            )
        if outgoing:
            middle_content.append(
                Panel(
                    create_trade_offer_table(outgoing, player_names),
                    title="[bold]Outgoing Offers[/bold]",
                    border_style="bright_blue",
                )
            )

        if middle_content:
            body_layout["middle"].update(Group(*middle_content))

    other_players = [p for p in state.players if p.id != current_player.id]
    body_layout["bottom"].update(
        create_wealth_table(other_players, show_all=state.config.public_wealth)
    )

    layout["body"].update(body_layout)

    if state.action_history:
        layout["footer"].update(
            create_action_log_table(
                state.action_history, limit=3, player_names=player_names
            )
        )

    return layout
