"""Base God agent interface.

All God agents must implement this interface to control
market events and wealth distribution.
"""

from abc import ABC, abstractmethod

from society.core.models import GodMode
from society.core.state import GameConfig, GodObservation, MarketEvent


class BaseGodAgent(ABC):
    """Abstract base class for God agents.

    Attributes:
        mode: The GodMode this agent implements.
        config: Agent-specific configuration.
    """

    def __init__(self, mode: GodMode, config: dict) -> None:
        """Initialize the God agent.

        Args:
            mode: The GodMode this agent implements.
            config: Agent-specific configuration dictionary.
        """
        self.mode = mode
        self.config = config

    @abstractmethod
    async def select_event(
        self,
        observation: GodObservation,
        available_events: list[MarketEvent],
    ) -> MarketEvent:
        """Choose the market event for this round.

        Args:
            observation: God's complete view of the game.
            available_events: Events available for selection.

        Returns:
            The selected MarketEvent.
        """
        pass

    @abstractmethod
    async def allocate_initial_wealth(
        self,
        player_count: int,
        config: GameConfig,
    ) -> list[int]:
        """Distribute initial wealth to players.

        Args:
            player_count: Number of players in the game.
            config: Game configuration with wealth bounds.

        Returns:
            List of wealth values, one per player in order.
        """
        pass
