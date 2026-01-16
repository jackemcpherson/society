"""Random God agent implementation.

This God agent makes random decisions for event selection
and wealth distribution.
"""

import random

from society.core.models import GodMode
from society.core.state import GameConfig, GodObservation, MarketEvent
from society.god.base import BaseGodAgent


class RandomGodAgent(BaseGodAgent):
    """God agent that makes random decisions.

    This implementation is useful for testing and provides
    baseline unpredictable gameplay.

    Attributes:
        mode: Always GodMode.RANDOM.
        config: Configuration dict with optional seed.
    """

    def __init__(self, config: dict) -> None:
        """Initialize the random God agent.

        Args:
            config: Configuration dict with optional keys:
                - seed: int for reproducibility
        """
        super().__init__(GodMode.RANDOM, config)
        seed = config.get("seed")
        self.rng = random.Random(seed)

    async def select_event(
        self,
        observation: GodObservation,
        available_events: list[MarketEvent],
    ) -> MarketEvent:
        """Randomly select a market event.

        Args:
            observation: God's complete view of the game.
            available_events: Events available for selection.

        Returns:
            Randomly chosen MarketEvent.

        Raises:
            ValueError: If no events are available.
        """
        if not available_events:
            raise ValueError("No events available")

        return self.rng.choice(available_events)

    async def allocate_initial_wealth(
        self,
        player_count: int,
        config: GameConfig,
    ) -> list[int]:
        """Randomly allocate initial wealth within configured bounds.

        Args:
            player_count: Number of players in the game.
            config: Game configuration with wealth bounds.

        Returns:
            List of random wealth values, one per player.
        """
        return [
            self.rng.randint(config.min_starting_wealth, config.max_starting_wealth)
            for _ in range(player_count)
        ]
