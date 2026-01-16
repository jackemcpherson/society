"""Gemini-powered God agent implementation.

Provides strategic God behavior using the Gemini API.
"""

import json
import os
import random

from society.core.models import GodMode
from society.core.state import GameConfig, GodObservation, MarketEvent
from society.god.base import BaseGodAgent


class GeminiGodAgent(BaseGodAgent):
    """God agent powered by Google's Gemini API.

    Makes strategic decisions about market events and wealth
    distribution to create interesting game dynamics.

    Attributes:
        mode: Always GodMode.LLM for this implementation.
        config: Agent configuration including API settings.
        client: Gemini API client instance.
        model: Model identifier string.
    """

    DEFAULT_MODEL = "gemini-2.0-flash"

    def __init__(self, config: dict) -> None:
        """Initialize the Gemini God agent.

        Args:
            config: Configuration dict with optional keys:
                - api_key: Gemini API key
                - model: Model identifier
        """
        super().__init__(GodMode.LLM, config)

        api_key = config.get("api_key") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "Gemini API key required. Set GOOGLE_API_KEY environment variable "
                "or pass api_key in config."
            )

        from google import genai

        self.client = genai.Client(api_key=api_key)
        self.model = config.get("model", self.DEFAULT_MODEL)

    async def select_event(
        self,
        observation: GodObservation,
        available_events: list[MarketEvent],
    ) -> MarketEvent:
        """Select a market event strategically.

        Args:
            observation: God's complete view of the game.
            available_events: Events available for selection.

        Returns:
            The selected MarketEvent.
        """
        if not available_events:
            raise ValueError("No events available")

        prompt = self._build_event_prompt(observation, available_events)

        try:
            from google.genai import types

            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.8,
                    max_output_tokens=512,
                    response_mime_type="application/json",
                ),
            )

            parsed = json.loads(response.text)
            event_id = parsed.get("event_id")

            for event in available_events:
                if event.id == event_id:
                    return event

        except (json.JSONDecodeError, KeyError, ValueError):
            pass

        return random.choice(available_events)

    async def allocate_initial_wealth(
        self,
        player_count: int,
        config: GameConfig,
    ) -> list[int]:
        """Allocate starting wealth to players.

        Creates varied but fair initial conditions.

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

    def _build_event_prompt(
        self,
        observation: GodObservation,
        available_events: list[MarketEvent],
    ) -> str:
        """Build the prompt for event selection.

        Args:
            observation: God's complete game view.
            available_events: Events available for selection.

        Returns:
            Formatted prompt string.
        """
        player_info = []
        for player in observation.all_players:
            infected_str = "infected" if observation.infection_status.get(player.name) else "healthy"
            role = observation.role_assignments.get(player.name, "citizen")
            role_str = role.value if hasattr(role, "value") else str(role)
            player_info.append(
                f"- {player.name}: {player.industry.value}, "
                f"{player.wealth} blocks, {infected_str}, {role_str}"
            )

        event_info = []
        for event in available_events:
            event_info.append(
                f"- {event.id}: targets {event.target_industry.value}, "
                f"adds {event.house_allocation} blocks"
            )

        newline = "\n"
        return f"""
You are God in the game Society. Your goal is to create dramatic,
entertaining gameplay while maintaining fairness.

Current game state (Round {observation.round}):
{newline.join(player_info)}

House Reserve: {observation.house_reserve} blocks

Available events:
{newline.join(event_info)}

Consider:
1. Who is closest to winning? Maybe help someone else catch up.
2. Who has been ignored recently? Give them attention.
3. What would create interesting trade dynamics?
4. Balance helping the underdog with rewarding good play.

Respond with JSON:
{{"reasoning": "Brief explanation", "event_id": "selected_event_id"}}
"""
