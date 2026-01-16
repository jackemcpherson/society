"""Random agent implementation for testing.

This agent makes random valid decisions, useful for testing
the game engine and as a baseline for comparison.
"""

import random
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


class RandomAgent(BaseAgent):
    """Agent that makes random decisions.

    This agent is primarily used for testing and establishing
    a baseline for game dynamics.

    Attributes:
        player_id: UUID of the player this agent controls.
        name: Display name for the player.
        config: Agent configuration with optional parameters:
            - pass_probability: Chance to pass instead of acting (default: 0.6)
            - accept_probability: Chance to accept offers (default: 0.5)
            - seed: Optional random seed for reproducibility
    """

    def __init__(self, player_id: UUID, name: str, config: dict) -> None:
        """Initialize the random agent.

        Args:
            player_id: UUID of the player this agent controls.
            name: Display name for the player.
            config: Configuration dict with optional keys:
                - pass_probability: float in [0, 1]
                - accept_probability: float in [0, 1]
                - seed: int for reproducibility
        """
        super().__init__(player_id, name, config)
        self.pass_probability = config.get("pass_probability", 0.6)
        self.accept_probability = config.get("accept_probability", 0.5)

        seed = config.get("seed")
        self.rng = random.Random(seed)

    async def choose_action(
        self,
        observation: PlayerObservation,
        valid_actions: list[ActionType],
        context: ActionContext,
    ) -> GameAction:
        """Select a random valid action.

        Args:
            observation: Player's view of the game state.
            valid_actions: Actions currently permitted.
            context: Additional context including available partners.

        Returns:
            GameAction with randomly chosen type and payload.
        """
        if (
            ActionType.PASS in valid_actions
            and self.rng.random() < self.pass_probability
        ):
            return GameAction(
                round=observation.round,
                phase=observation.phase,
                actor_id=self.player_id,
                actor_name=self.name,
                action_type=ActionType.PASS,
                payload={},
            )

        if ActionType.DECLARE in valid_actions:
            if observation.own_wealth >= context.config.victory_threshold:
                if self.rng.random() < 0.8:
                    return GameAction(
                        round=observation.round,
                        phase=observation.phase,
                        actor_id=self.player_id,
                        actor_name=self.name,
                        action_type=ActionType.DECLARE,
                        payload={"confirmed": True},
                    )

        if ActionType.CHALLENGE in valid_actions:
            if self.rng.random() < 0.3:
                return GameAction(
                    round=observation.round,
                    phase=observation.phase,
                    actor_id=self.player_id,
                    actor_name=self.name,
                    action_type=ActionType.CHALLENGE,
                    payload={"target": context.current_declarant},
                )

        if ActionType.PROPOSE_OFFER in valid_actions and context.available_partners:
            recipient_name = self.rng.choice(context.available_partners)

            max_give = min(observation.own_wealth, 5)
            give = self.rng.randint(1, max(1, max_give))
            receive = self.rng.randint(1, 5)

            return GameAction(
                round=observation.round,
                phase=observation.phase,
                actor_id=self.player_id,
                actor_name=self.name,
                action_type=ActionType.PROPOSE_OFFER,
                payload={
                    "recipient_name": recipient_name,
                    "give": give,
                    "receive": receive,
                },
            )

        return GameAction(
            round=observation.round,
            phase=observation.phase,
            actor_id=self.player_id,
            actor_name=self.name,
            action_type=ActionType.PASS,
            payload={},
        )

    async def respond_to_offer(
        self,
        observation: PlayerObservation,
        offer: TradeOffer,
    ) -> Literal["accept", "reject", "counter"]:
        """Randomly respond to a trade offer.

        Args:
            observation: Player's current view of the game.
            offer: The trade offer to respond to.

        Returns:
            Random response: "accept", "reject", or "counter".
        """
        if self.rng.random() < self.accept_probability:
            return "accept"
        elif self.rng.random() < 0.2:
            return "counter"
        else:
            return "reject"
