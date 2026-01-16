"""User prompts and input handling for the Society CLI.

This module provides functions for collecting user input during gameplay,
including trade offers, declarations, and menu selections.
"""


from rich.console import Console
from rich.prompt import Confirm, IntPrompt, Prompt
from rich.table import Table

from society.core.models import ActionType, Phase
from society.core.state import (
    ActionContext,
    GameState,
    PlayerObservation,
    TradeOffer,
)

console = Console()


def prompt_player_name(default: str | None = None) -> str:
    """Prompt for a player name.

    Args:
        default: Default name to use if none provided.

    Returns:
        The entered player name.
    """
    if default:
        return Prompt.ask("Enter your name", default=default)
    return Prompt.ask("Enter your name")


def prompt_player_count(min_players: int = 3, max_players: int = 8) -> int:
    """Prompt for number of players.

    Args:
        min_players: Minimum allowed players.
        max_players: Maximum allowed players.

    Returns:
        The number of players.
    """
    while True:
        count = IntPrompt.ask(
            f"Number of players ({min_players}-{max_players})",
            default=4,
        )
        if min_players <= count <= max_players:
            return count
        console.print(f"[red]Please enter a number between {min_players} and {max_players}[/red]")


def prompt_god_mode() -> str:
    """Prompt for God player mode selection.

    Returns:
        The selected God mode ("human", "random", or "llm").
    """
    console.print("\n[bold]Select God Mode:[/bold]")
    console.print("  [cyan]1.[/cyan] Human - You control God")
    console.print("  [cyan]2.[/cyan] Random - God makes random choices")
    console.print("  [cyan]3.[/cyan] LLM - AI controls God (requires API key)")

    while True:
        choice = Prompt.ask("Select mode", choices=["1", "2", "3"], default="2")
        mode_map = {"1": "human", "2": "random", "3": "llm"}
        return mode_map[choice]


def prompt_action_selection(
    observation: PlayerObservation,
    valid_actions: list[ActionType],
    context: ActionContext,
) -> tuple[ActionType, dict]:
    """Prompt for action selection during gameplay.

    Args:
        observation: Player's current view.
        valid_actions: List of valid actions.
        context: Action context with available partners.

    Returns:
        Tuple of (selected action type, action payload).
    """
    console.print("\n[bold bright_cyan]Your Turn[/bold bright_cyan]")
    console.print(f"[dim]Wealth: {observation.own_wealth} blocks | Victory: {context.config.victory_threshold}[/dim]")

    action_display = []
    for i, action in enumerate(valid_actions, 1):
        action_name = action.value.replace("_", " ").title()
        action_display.append(f"  [cyan]{i}.[/cyan] {action_name}")

    console.print("\n[bold]Available Actions:[/bold]")
    for display in action_display:
        console.print(display)

    while True:
        choice = Prompt.ask(
            "Select action",
            choices=[str(i) for i in range(1, len(valid_actions) + 1)],
        )
        selected_action = valid_actions[int(choice) - 1]

        payload = _get_action_payload(selected_action, observation, context)
        if payload is not None:
            return selected_action, payload

        console.print("[yellow]Action cancelled. Choose again.[/yellow]")


def _get_action_payload(
    action: ActionType,
    observation: PlayerObservation,
    context: ActionContext,
) -> dict | None:
    """Get the payload for a specific action.

    Args:
        action: The action type.
        observation: Player's current view.
        context: Action context.

    Returns:
        Action payload dict, or None if action was cancelled.
    """
    if action == ActionType.PASS:
        return {}

    elif action == ActionType.DECLARE:
        if observation.own_wealth >= context.config.victory_threshold:
            confirmed = Confirm.ask(
                f"[bold]Declare victory with {observation.own_wealth} blocks?[/bold]"
            )
            if confirmed:
                return {"confirmed": True}
        else:
            console.print(f"[red]You only have {observation.own_wealth} blocks![/red]")
            bluff = Confirm.ask("[yellow]Declare anyway (bluff)?[/yellow]")
            if bluff:
                return {"confirmed": True}
        return None

    elif action == ActionType.CHALLENGE:
        if context.current_declarant:
            confirmed = Confirm.ask(
                f"[bold]Challenge {context.current_declarant}'s declaration?[/bold]"
            )
            if confirmed:
                return {"target": context.current_declarant}
        return None

    elif action == ActionType.PROPOSE_OFFER:
        return _prompt_trade_offer(observation, context)

    elif action == ActionType.ACCEPT_OFFER or action == ActionType.REJECT_OFFER:
        return {}

    elif action == ActionType.COUNTER_OFFER:
        return _prompt_counter_offer(observation, context)

    return {}


def _prompt_trade_offer(
    observation: PlayerObservation,
    context: ActionContext,
) -> dict | None:
    """Prompt for creating a trade offer.

    Args:
        observation: Player's current view.
        context: Action context with available partners.

    Returns:
        Trade offer payload, or None if cancelled.
    """
    if not context.available_partners:
        console.print("[red]No available trade partners.[/red]")
        return None

    console.print("\n[bold]Available Trade Partners:[/bold]")
    for i, partner in enumerate(context.available_partners, 1):
        industry = observation.all_industries.get(partner, "Unknown")
        console.print(f"  [cyan]{i}.[/cyan] {partner} ({industry})")

    console.print("  [cyan]0.[/cyan] Cancel")

    while True:
        choice = Prompt.ask(
            "Select partner",
            choices=[str(i) for i in range(len(context.available_partners) + 1)],
        )
        if choice == "0":
            return None

        recipient_name = context.available_partners[int(choice) - 1]
        break

    console.print(f"\n[bold]Trade with {recipient_name}[/bold]")
    console.print(f"[dim]Your wealth: {observation.own_wealth} blocks[/dim]")

    give = IntPrompt.ask("Blocks to give", default=1)
    if give > observation.own_wealth:
        console.print(f"[red]You only have {observation.own_wealth} blocks![/red]")
        return None

    receive = IntPrompt.ask("Blocks to receive", default=1)

    console.print("\n[bold]Proposed Trade:[/bold]")
    console.print(f"  You give: [red]{give}[/red] blocks")
    console.print(f"  You receive: [green]{receive}[/green] blocks")

    confirmed = Confirm.ask("Confirm offer?")
    if not confirmed:
        return None

    return {
        "recipient_name": recipient_name,
        "give": give,
        "receive": receive,
    }


def _prompt_counter_offer(
    observation: PlayerObservation,
    context: ActionContext,
) -> dict | None:
    """Prompt for creating a counter offer.

    Args:
        observation: Player's current view.
        context: Action context.

    Returns:
        Counter offer payload, or None if cancelled.
    """
    console.print("\n[bold]Counter Offer[/bold]")
    console.print(f"[dim]Your wealth: {observation.own_wealth} blocks[/dim]")

    give = IntPrompt.ask("Blocks to give", default=1)
    if give > observation.own_wealth:
        console.print(f"[red]You only have {observation.own_wealth} blocks![/red]")
        return None

    receive = IntPrompt.ask("Blocks to receive", default=1)

    confirmed = Confirm.ask(f"Counter with give={give}, receive={receive}?")
    if not confirmed:
        return None

    return {
        "give": give,
        "receive": receive,
    }


def prompt_offer_response(
    observation: PlayerObservation,
    offer: TradeOffer,
    proposer_name: str,
) -> str:
    """Prompt for response to an incoming trade offer.

    Args:
        observation: Player's current view.
        offer: The incoming trade offer.
        proposer_name: Name of the player who made the offer.

    Returns:
        Response string: "accept", "reject", or "counter".
    """
    console.print(f"\n[bold bright_yellow]Incoming Trade Offer from {proposer_name}[/bold bright_yellow]")
    console.print(f"  They give you: [green]{offer.give}[/green] blocks")
    console.print(f"  They want: [red]{offer.receive}[/red] blocks")
    console.print(f"  [dim]Your current wealth: {observation.own_wealth}[/dim]")

    if offer.receive > observation.own_wealth:
        console.print("[red]Warning: You don't have enough blocks to accept this![/red]")

    console.print("\n[bold]Options:[/bold]")
    console.print("  [cyan]1.[/cyan] Accept")
    console.print("  [cyan]2.[/cyan] Reject")
    console.print("  [cyan]3.[/cyan] Counter")

    choice = Prompt.ask("Your response", choices=["1", "2", "3"])
    response_map = {"1": "accept", "2": "reject", "3": "counter"}
    return response_map[choice]


def prompt_event_selection(
    events: list,
    state: GameState,
) -> int:
    """Prompt God for market event selection.

    Args:
        events: List of available market events.
        state: Current game state.

    Returns:
        Index of selected event.
    """
    console.print("\n[bold bright_magenta]God's Turn - Select Market Event[/bold bright_magenta]")

    table = Table(title="Available Events", border_style="bright_magenta")
    table.add_column("#", style="cyan", width=3)
    table.add_column("Event", style="bright_white")
    table.add_column("Target Industry", style="bright_yellow")
    table.add_column("House Allocation", style="bright_green", justify="right")

    for i, event in enumerate(events, 1):
        table.add_row(
            str(i),
            event.id.replace("_", " ").title(),
            event.target_industry.value.capitalize(),
            str(event.house_allocation),
        )

    console.print(table)

    while True:
        choice = Prompt.ask(
            "Select event",
            choices=[str(i) for i in range(1, len(events) + 1)],
        )
        return int(choice) - 1


def prompt_continue() -> bool:
    """Prompt to continue or quit.

    Returns:
        True to continue, False to quit.
    """
    return Confirm.ask("\nContinue to next round?", default=True)


def prompt_play_again() -> bool:
    """Prompt to play again after game ends.

    Returns:
        True to play again, False to quit.
    """
    return Confirm.ask("\nPlay again?", default=False)


def display_round_start(round_num: int, phase: Phase) -> None:
    """Display the start of a new round.

    Args:
        round_num: The round number.
        phase: Current phase.
    """
    console.rule(f"[bold bright_white]Round {round_num}[/bold bright_white]")


def display_phase_change(phase: Phase) -> None:
    """Display a phase change.

    Args:
        phase: The new phase.
    """
    phase_colors = {
        Phase.MARKET: "bright_yellow",
        Phase.NEGOTIATION: "bright_blue",
        Phase.RESOLUTION: "bright_green",
        Phase.DECLARATION: "bright_red",
        Phase.CHALLENGE_PENDING: "bright_magenta",
        Phase.TERMINAL: "dim white",
    }
    color = phase_colors.get(phase, "white")
    phase_name = phase.value.replace("_", " ").upper()
    console.print(f"\n[{color}]>>> {phase_name} PHASE <<<[/{color}]")


def display_event(event) -> None:
    """Display a market event.

    Args:
        event: The market event to display.
    """
    console.print(f"\n[bold bright_cyan]Market Event: {event.id.replace('_', ' ').title()}[/bold bright_cyan]")
    console.print(f"[dim]{event.description}[/dim]")
    console.print(f"Target Industry: [bright_yellow]{event.target_industry.value.capitalize()}[/bright_yellow]")


def display_trade_executed(
    proposer_name: str,
    recipient_name: str,
    give: int,
    receive: int,
) -> None:
    """Display an executed trade.

    Args:
        proposer_name: Name of proposer.
        recipient_name: Name of recipient.
        give: Blocks given by proposer.
        receive: Blocks received by proposer.
    """
    console.print(
        f"  [bright_green]Trade executed:[/bright_green] {proposer_name} "
        f"gives {give} to {recipient_name} for {receive}"
    )


def display_infection_spread(player_names: list[str]) -> None:
    """Display infection spreading.

    Args:
        player_names: Names of newly infected players.
    """
    if player_names:
        console.print(f"  [bright_red]Infection spread to: {', '.join(player_names)}[/bright_red]")


def display_victory(
    victory_type: str,
    winners: list[str],
) -> None:
    """Display the game victory.

    Args:
        victory_type: Type of victory.
        winners: List of winner names.
    """
    console.print("\n")
    console.rule("[bold bright_green]GAME OVER[/bold bright_green]")
    console.print(f"\n[bold]Victory Type:[/bold] [bright_yellow]{victory_type.replace('_', ' ').upper()}[/bright_yellow]")
    console.print(f"[bold]Winners:[/bold] [bright_green]{', '.join(winners)}[/bright_green]")
    console.print("\n[dim]God always wins.[/dim]")
