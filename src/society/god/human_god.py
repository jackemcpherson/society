"""Human-controlled God agent implementation.

This module provides a God agent that prompts a human for decisions
about market events and wealth distribution.
"""

import random

from society.core.models import GodMode
from society.core.state import GameConfig, GodObservation, MarketEvent
from society.god.base import BaseGodAgent


class HumanGodAgent(BaseGodAgent):
    """God agent controlled by a human player.

    This implementation prompts the human for event selection and
    displays complete game information to help with decisions.

    Attributes:
        mode: Always GodMode.HUMAN.
        config: Agent configuration (unused).
    """

    def __init__(self, config: dict) -> None:
        """Initialize the human God agent.

        Args:
            config: Configuration dict (unused for human).
        """
        super().__init__(GodMode.HUMAN, config)

    async def select_event(
        self,
        observation: GodObservation,
        available_events: list[MarketEvent],
    ) -> MarketEvent:
        """Prompt the human God to select a market event.

        Args:
            observation: God's complete view of the game.
            available_events: Events available for selection.

        Returns:
            The selected MarketEvent.

        Raises:
            ValueError: If no events are available.
        """
        if not available_events:
            raise ValueError("No events available")

        from rich.console import Console
        from rich.table import Table

        from society.cli.prompts import prompt_event_selection

        console = Console()

        console.print("\n[bold bright_magenta]God's View - Complete Information[/bold bright_magenta]")

        player_table = Table(title="All Players", border_style="bright_magenta")
        player_table.add_column("Name", style="bright_white")
        player_table.add_column("Industry", style="bright_yellow")
        player_table.add_column("Wealth", justify="right", style="bright_cyan")
        player_table.add_column("Role", style="dim")
        player_table.add_column("Infected", style="bright_red")

        for player in observation.all_players:
            role = observation.role_assignments.get(player.name, "citizen")
            infected = observation.infection_status.get(player.name, False)

            player_table.add_row(
                player.name,
                player.industry.value.capitalize(),
                str(player.wealth),
                role.value.replace("_", " ").title(),
                "[red]Yes[/red]" if infected else "[green]No[/green]",
            )

        console.print(player_table)
        console.print(f"\n[dim]House Reserve: {observation.house_reserve} blocks[/dim]")

        index = prompt_event_selection(available_events, None)
        return available_events[index]

    async def allocate_initial_wealth(
        self,
        player_count: int,
        config: GameConfig,
    ) -> list[int]:
        """Allocate initial wealth with human input or defaults.

        For simplicity, this uses random allocation within bounds.
        Could be extended to allow human specification.

        Args:
            player_count: Number of players in the game.
            config: Game configuration with wealth bounds.

        Returns:
            List of wealth values, one per player.
        """
        return [
            random.randint(config.min_starting_wealth, config.max_starting_wealth)
            for _ in range(player_count)
        ]
