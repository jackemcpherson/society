"""Reusable UI components for the Society game.

This module provides Rich-based components for rendering game state elements
including player info, market events, trade offers, and action history.
"""

from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from society.core.models import Phase
from society.core.state import GameState, MarketEvent, Player, TradeOffer
from society.ui.themes import (
    SYMBOLS,
    UI_STYLES,
    format_blocks,
    get_industry_color,
    get_phase_color,
    get_role_color,
)


def create_title_panel(text: str, subtitle: str | None = None) -> Panel:
    """Create a styled title panel.

    Args:
        text: Main title text.
        subtitle: Optional subtitle text.

    Returns:
        Rich Panel with styled title.
    """
    if subtitle:
        content = Group(
            Text(text, style=UI_STYLES["title"], justify="center"),
            Text(subtitle, style=UI_STYLES["subtitle"], justify="center"),
        )
    else:
        content = Text(text, style=UI_STYLES["title"], justify="center")

    return Panel(content, border_style="bright_white")


def create_player_info_panel(player: Player, show_role: bool = True) -> Panel:
    """Create a panel showing player information.

    Args:
        player: Player object to display.
        show_role: Whether to show the secret role.

    Returns:
        Rich Panel with player information.
    """
    lines = []

    name_text = Text(player.name, style="bold bright_white")
    lines.append(name_text)

    industry_color = get_industry_color(player.industry.value)
    industry_text = Text("Industry: ", style=UI_STYLES["dim"])
    industry_text.append(player.industry.value.capitalize(), style=industry_color)
    lines.append(industry_text)

    wealth_text = Text("Wealth: ", style=UI_STYLES["dim"])
    wealth_text.append(format_blocks(player.wealth), style=UI_STYLES["wealth"])
    lines.append(wealth_text)

    if show_role:
        role_color = get_role_color(player.role.value)
        role_text = Text("Role: ", style=UI_STYLES["dim"])
        role_text.append(player.role.value.replace("_", " ").title(), style=role_color)
        lines.append(role_text)

    infection_symbol = SYMBOLS["infected"] if player.infected else SYMBOLS["healthy"]
    infection_style = UI_STYLES["infected"] if player.infected else UI_STYLES["healthy"]
    infection_text = Text("Status: ", style=UI_STYLES["dim"])
    infection_text.append(f"{infection_symbol} ", style=infection_style)
    infection_text.append(
        "Infected" if player.infected else "Healthy", style=infection_style
    )
    lines.append(infection_text)

    if player.announced_hpv:
        announced_text = Text("[!] HPV Announced Publicly", style=UI_STYLES["warning"])
        lines.append(announced_text)

    content = Group(*lines)
    border_color = get_industry_color(player.industry.value)
    return Panel(
        content, title=f"[bold]{player.name}[/bold]", border_style=border_color
    )


def create_phase_banner(phase: Phase, round_num: int) -> Panel:
    """Create a banner displaying the current phase.

    Args:
        phase: Current game phase.
        round_num: Current round number.

    Returns:
        Rich Panel with phase information.
    """
    phase_color = get_phase_color(phase.value)
    phase_name = phase.value.replace("_", " ").upper()

    content = Group(
        Text(f"Round {round_num}", style=UI_STYLES["subtitle"], justify="center"),
        Text(phase_name, style=phase_color, justify="center"),
    )

    return Panel(content, border_style=phase_color, expand=False)


def create_market_event_panel(
    event: MarketEvent, hide_allocation: bool = True
) -> Panel:
    """Create a panel displaying a market event.

    Args:
        event: Market event to display.
        hide_allocation: Whether to hide house allocation amount.

    Returns:
        Rich Panel with event details.
    """
    lines = []

    title_text = Text("MARKET EVENT", style=UI_STYLES["header"])
    lines.append(title_text)
    lines.append(Text(""))

    industry_color = get_industry_color(event.target_industry.value)
    target_text = Text("Target Industry: ", style=UI_STYLES["dim"])
    target_text.append(event.target_industry.value.capitalize(), style=industry_color)
    lines.append(target_text)

    lines.append(Text(""))
    desc_text = Text(event.description, style=UI_STYLES["event"])
    lines.append(desc_text)

    if not hide_allocation:
        lines.append(Text(""))
        alloc_text = Text("House Allocation: ", style=UI_STYLES["dim"])
        alloc_text.append(format_blocks(event.house_allocation), style=UI_STYLES["god"])
        lines.append(alloc_text)

    content = Group(*lines)
    return Panel(content, border_style="bright_cyan", title="[Event]")


def create_trade_offer_table(offers: list[TradeOffer], player_names: dict) -> Table:
    """Create a table of trade offers.

    Args:
        offers: List of trade offers to display.
        player_names: Mapping of player IDs to names.

    Returns:
        Rich Table with trade offers.
    """
    table = Table(title="Active Trade Offers", border_style="bright_blue")
    table.add_column("From", style="bright_white")
    table.add_column("To", style="bright_white")
    table.add_column("Gives", style=UI_STYLES["trade_negative"], justify="right")
    table.add_column("Receives", style=UI_STYLES["trade_positive"], justify="right")
    table.add_column("Status", style="bright_yellow")

    for offer in offers:
        proposer_name = player_names.get(offer.proposer_id, "Unknown")
        recipient_name = player_names.get(offer.recipient_id, "Unknown")

        table.add_row(
            proposer_name,
            recipient_name,
            format_blocks(offer.give),
            format_blocks(offer.receive),
            offer.status.capitalize(),
        )

    return table


def create_wealth_table(players: list[Player], show_all: bool = False) -> Table:
    """Create a table of player wealth.

    Args:
        players: List of players.
        show_all: If True, show all wealth; if False, show only announced values.

    Returns:
        Rich Table with wealth information.
    """
    table = Table(title="Player Wealth", border_style="yellow")
    table.add_column("Player", style="bright_white")
    table.add_column("Industry", style="cyan")
    table.add_column("Wealth", justify="right", style=UI_STYLES["wealth"])
    table.add_column("Status", justify="center")

    for player in players:
        wealth_display = format_blocks(player.wealth) if show_all else "???"
        status = SYMBOLS["infected"] if player.announced_hpv else ""

        industry_name = player.industry.value.capitalize()

        table.add_row(player.name, industry_name, wealth_display, status)

    return table


def create_game_status_panel(state: GameState) -> Panel:
    """Create a panel with overall game status.

    Args:
        state: Current game state.

    Returns:
        Rich Panel with game status.
    """
    lines = []

    round_text = Text("Round: ", style=UI_STYLES["dim"])
    round_text.append(str(state.round), style="bright_white")
    lines.append(round_text)

    phase_color = get_phase_color(state.phase.value)
    phase_text = Text("Phase: ", style=UI_STYLES["dim"])
    phase_text.append(state.phase.value.replace("_", " ").title(), style=phase_color)
    lines.append(phase_text)

    players_text = Text("Players: ", style=UI_STYLES["dim"])
    players_text.append(str(state.player_count), style="bright_white")
    lines.append(players_text)

    threshold_text = Text("Victory Threshold: ", style=UI_STYLES["dim"])
    threshold_text.append(
        format_blocks(state.config.victory_threshold), style=UI_STYLES["wealth"]
    )
    lines.append(threshold_text)

    if state.current_event:
        lines.append(Text(""))
        event_text = Text("Current Event: ", style=UI_STYLES["dim"])
        event_text.append(state.current_event.id, style=UI_STYLES["event"])
        lines.append(event_text)

    content = Group(*lines)
    return Panel(content, title="[bold]Game Status[/bold]", border_style="cyan")


def create_action_log_table(
    actions: list, limit: int = 5, player_names: dict | None = None
) -> Table:
    """Create a table of recent game actions.

    Args:
        actions: List of GameAction objects.
        limit: Maximum number of actions to display.
        player_names: Optional mapping of player IDs to names.

    Returns:
        Rich Table with action history.
    """
    table = Table(title="Recent Actions", border_style="dim white")
    table.add_column("Round", style="dim white", width=5)
    table.add_column("Phase", style="cyan", width=15)
    table.add_column("Actor", style="bright_white", width=15)
    table.add_column("Action", style="bright_yellow")

    recent_actions = actions[-limit:] if len(actions) > limit else actions

    for action in recent_actions:
        phase_name = action.phase.value.replace("_", " ").title()
        actor_name = action.actor_name

        action_desc = action.action_type.value.replace("_", " ").title()

        table.add_row(
            str(action.round),
            phase_name,
            actor_name,
            action_desc,
        )

    return table


def create_victory_panel(
    victory_type: str, winners: list[str], final_state: str | None = None
) -> Panel:
    """Create a panel announcing game victory.

    Args:
        victory_type: Type of victory achieved.
        winners: List of winner names.
        final_state: Optional final game state description.

    Returns:
        Rich Panel announcing victory.
    """
    lines = []

    title_text = Text("GAME OVER", style=UI_STYLES["success"])
    lines.append(title_text)
    lines.append(Text(""))

    victory_text = Text("Victory Type: ", style=UI_STYLES["dim"])
    victory_text.append(
        victory_type.replace("_", " ").upper(), style=UI_STYLES["success"]
    )
    lines.append(victory_text)

    lines.append(Text(""))
    winners_text = Text("Winners: ", style=UI_STYLES["dim"])
    winners_text.append(", ".join(winners), style=UI_STYLES["success"])
    lines.append(winners_text)

    if final_state:
        lines.append(Text(""))
        lines.append(Text(final_state, style=UI_STYLES["info"]))

    content = Group(*lines)
    return Panel(
        content,
        title="[bold bright_white]Victory![/bold bright_white]",
        border_style="bright_green",
    )


def create_info_box(message: str, title: str = "Info", style: str = "info") -> Panel:
    """Create a simple info box.

    Args:
        message: Message to display.
        title: Box title.
        style: Style name from UI_STYLES.

    Returns:
        Rich Panel with the message.
    """
    text = Text(message, style=UI_STYLES.get(style, UI_STYLES["info"]))
    return Panel(text, title=f"[bold]{title}[/bold]", border_style="bright_white")
