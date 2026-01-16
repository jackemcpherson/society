"""Base agent interface for Society players.

All player agents must implement this interface to participate
in the game. Agents receive observations and return actions
without direct access to game state.
"""

from abc import ABC, abstractmethod
from typing import Literal
from uuid import UUID

from society.core.models import ActionType
from society.core.state import (
    ActionContext,
    GameAction,
    PlayerObservation,
    TradeOffer,
)


class BaseAgent(ABC):
    """Abstract base class for all player agents.

    Agents receive observations and return actions. They should not
    directly access or modify game state.

    Attributes:
        player_id: UUID of the player this agent controls.
        name: Display name for the player.
        config: Agent-specific configuration.
    """

    def __init__(self, player_id: UUID, name: str, config: dict) -> None:
        """Initialize the agent.

        Args:
            player_id: UUID of the player this agent controls.
            name: Display name for the player.
            config: Agent-specific configuration dictionary.
        """
        self.player_id = player_id
        self.name = name
        self.config = config

    @abstractmethod
    async def choose_action(
        self,
        observation: PlayerObservation,
        valid_actions: list[ActionType],
        context: ActionContext,
    ) -> GameAction:
        """Select an action based on current observation.

        Args:
            observation: Player's view of the game state.
            valid_actions: Actions currently permitted.
            context: Additional context including pending offers.

        Returns:
            GameAction with appropriate type and payload.
        """
        pass

    @abstractmethod
    async def respond_to_offer(
        self,
        observation: PlayerObservation,
        offer: TradeOffer,
    ) -> Literal["accept", "reject", "counter"]:
        """Handle an incoming trade offer.

        Args:
            observation: Player's current view of the game.
            offer: The trade offer to respond to.

        Returns:
            Response string indicating the chosen action.
        """
        pass

    async def on_game_start(self, observation: PlayerObservation) -> None:
        """Called when the game begins.

        Override this method to implement setup logic.

        Args:
            observation: Initial game state observation.
        """
        pass

    async def on_game_end(
        self,
        final_state: PlayerObservation,
        won: bool,
    ) -> None:
        """Called when the game ends.

        Override this method to implement cleanup or learning.

        Args:
            final_state: Final game state observation.
            won: Whether this agent won the game.
        """
        pass
