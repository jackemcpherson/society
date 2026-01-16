"""Human agent implementation for interactive play.

This agent prompts a human player for input using the CLI prompts module.
"""

from typing import Literal
from uuid import UUID

from society.agents.base import BaseAgent
from society.core.models import ActionType
from society.core.state import (
    ActionContext,
    GameAction,
    PlayerObservation,
    TradeOffer,
)


class HumanAgent(BaseAgent):
    """Agent that prompts a human for decisions.

    This agent uses the CLI prompts module to collect input from
    a human player during gameplay.

    Attributes:
        player_id: UUID of the player this agent controls.
        name: Display name for the player.
        config: Agent configuration (unused for human agent).
    """

    def __init__(self, player_id: UUID, name: str, config: dict) -> None:
        """Initialize the human agent.

        Args:
            player_id: UUID of the player this agent controls.
            name: Display name for the player.
            config: Configuration dict (unused for human).
        """
        super().__init__(player_id, name, config)

    async def choose_action(
        self,
        observation: PlayerObservation,
        valid_actions: list[ActionType],
        context: ActionContext,
    ) -> GameAction:
        """Prompt the human player for an action.

        Args:
            observation: Player's view of the game state.
            valid_actions: Actions currently permitted.
            context: Additional context including pending offers.

        Returns:
            GameAction with the player's chosen action.
        """
        from rich.console import Console

        from society.cli.prompts import prompt_action_selection
        from society.ui.renderer import GameRenderer

        renderer = GameRenderer(Console())
        renderer.render_player_view(
            _create_minimal_state(observation, self.player_id, self.name),
            _create_minimal_player(observation, self.player_id, self.name),
        )

        action_type, payload = prompt_action_selection(observation, valid_actions, context)

        return GameAction(
            round=observation.round,
            phase=observation.phase,
            actor_id=self.player_id,
            actor_name=self.name,
            action_type=action_type,
            payload=payload,
        )

    async def respond_to_offer(
        self,
        observation: PlayerObservation,
        offer: TradeOffer,
    ) -> Literal["accept", "reject", "counter"]:
        """Prompt the human player to respond to an offer.

        Args:
            observation: Player's current view of the game.
            offer: The trade offer to respond to.

        Returns:
            Response string indicating the player's choice.
        """
        from society.cli.prompts import prompt_offer_response

        proposer_name = "Unknown"
        for name, industry in observation.all_industries.items():
            if name != self.name:
                proposer_name = name
                break

        for o in observation.incoming_offers:
            if o.id == offer.id:
                for name in observation.all_industries:
                    if name != self.name:
                        proposer_name = name
                        break
                break

        return prompt_offer_response(observation, offer, proposer_name)

    async def on_game_start(self, observation: PlayerObservation) -> None:
        """Display game start information to the player.

        Args:
            observation: Initial game state observation.
        """
        from rich.console import Console

        console = Console()
        console.print(f"\n[bold bright_cyan]Welcome, {self.name}![/bold bright_cyan]")
        console.print(f"[dim]Your role: {observation.own_role.value.replace('_', ' ').title()}[/dim]")
        console.print(f"[dim]Your industry: {observation.all_industries.get(self.name, 'Unknown').value}[/dim]")
        console.print(f"[dim]Starting wealth: {observation.own_wealth} blocks[/dim]")

        if observation.own_role.value == "hpv_carrier":
            console.print("\n[bold bright_red]You are the HPV Carrier![/bold bright_red]")
            console.print("[dim]Spread infection to all players to win.[/dim]")
        elif observation.own_role.value == "communist":
            console.print("\n[bold bright_yellow]You are the Communist![/bold bright_yellow]")
            console.print("[dim]Have the minimum wealth when someone wins to steal victory.[/dim]")

        input("\nPress Enter to begin...")

    async def on_game_end(
        self,
        final_state: PlayerObservation,
        won: bool,
    ) -> None:
        """Display game end information to the player.

        Args:
            final_state: Final game state observation.
            won: Whether this player won.
        """
        from rich.console import Console

        console = Console()

        if won:
            console.print(f"\n[bold bright_green]Congratulations, {self.name}! You won![/bold bright_green]")
        else:
            console.print(f"\n[bold bright_red]Sorry, {self.name}. Better luck next time.[/bold bright_red]")

        console.print(f"[dim]Final wealth: {final_state.own_wealth} blocks[/dim]")


def _create_minimal_state(observation: PlayerObservation, player_id: UUID, name: str):
    """Create a minimal GameState-like object for rendering.

    Args:
        observation: Player observation.
        player_id: Player's UUID.
        name: Player's name.

    Returns:
        A minimal state object for the renderer.
    """
    from society.core.models import GodMode
    from society.core.state import GameConfig, GameState, GodState, Player

    players = []
    for player_name, industry in observation.all_industries.items():
        if player_name == name:
            players.append(Player(
                id=player_id,
                name=player_name,
                industry=industry,
                wealth=observation.own_wealth,
                role=observation.own_role,
                infected=observation.own_infected,
                announced_hpv=observation.announced_hpv.get(player_name, False),
                agent_type="human",
            ))
        else:
            wealth = 0
            if observation.all_wealth:
                wealth = observation.all_wealth.get(player_name, 0) or 0
            players.append(Player(
                id=UUID(int=0),
                name=player_name,
                industry=industry,
                wealth=wealth,
                announced_hpv=observation.announced_hpv.get(player_name, False),
                agent_type="random",
            ))

    return GameState(
        round=observation.round,
        phase=observation.phase,
        players=players,
        god=GodState(mode=GodMode.RANDOM, house_reserve=0),
        config=GameConfig(),
        pending_offers=observation.incoming_offers + observation.outgoing_offers,
        current_event=_create_event(observation),
        action_history=[],
    )


def _create_minimal_player(observation: PlayerObservation, player_id: UUID, name: str):
    """Create a minimal Player object for rendering.

    Args:
        observation: Player observation.
        player_id: Player's UUID.
        name: Player's name.

    Returns:
        A Player object.
    """
    from society.core.state import Player

    return Player(
        id=player_id,
        name=name,
        industry=observation.all_industries.get(name, "lumber"),
        wealth=observation.own_wealth,
        role=observation.own_role,
        infected=observation.own_infected,
        announced_hpv=observation.announced_hpv.get(name, False),
        agent_type="human",
    )


def _create_event(observation: PlayerObservation):
    """Create a market event from observation if available.

    Args:
        observation: Player observation.

    Returns:
        MarketEvent or None.
    """
    if observation.current_event_description and observation.target_industry:
        from society.core.state import MarketEvent

        return MarketEvent(
            id="current_event",
            target_industry=observation.target_industry,
            demand_multiplier=1.0,
            house_allocation=0,
            description=observation.current_event_description,
        )
    return None
