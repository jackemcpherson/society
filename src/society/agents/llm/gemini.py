"""Gemini-powered LLM agent implementation.

This module provides an agent that uses Google's Gemini API
to make game decisions through natural language reasoning.
"""

import json
import os
from typing import Literal
from uuid import UUID

from society.agents.base import BaseAgent
from society.agents.llm.prompts import (
    OFFER_EVALUATION_PROMPT,
    ROLE_INSTRUCTIONS,
    SYSTEM_PROMPT_TEMPLATE,
)
from society.core.models import ActionType
from society.core.state import (
    ActionContext,
    GameAction,
    PlayerObservation,
    TradeOffer,
)


class GeminiAgent(BaseAgent):
    """Agent powered by Google's Gemini API.

    Uses Gemini 2.0 Flash for fast, cost-effective game decisions.

    Attributes:
        player_id: UUID of the player this agent controls.
        name: Display name for the player.
        config: Agent configuration including API settings.
        client: Gemini API client instance.
        model: Model identifier string.
        temperature: Sampling temperature for responses.
        max_retries: Maximum retry attempts for failed API calls.
    """

    DEFAULT_MODEL = "gemini-2.0-flash"

    def __init__(self, player_id: UUID, name: str, config: dict) -> None:
        """Initialize the Gemini agent.

        Args:
            player_id: UUID of the player this agent controls.
            name: Display name for the player.
            config: Configuration dict with optional keys:
                - api_key: Gemini API key (or use GOOGLE_API_KEY env var)
                - model: Model identifier (default: gemini-2.0-flash)
                - temperature: Sampling temperature (default: 0.7)
                - max_retries: Retry count for failures (default: 3)
        """
        super().__init__(player_id, name, config)

        api_key = config.get("api_key") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "Gemini API key required. Set GOOGLE_API_KEY environment variable "
                "or pass api_key in config."
            )

        from google import genai

        self.client = genai.Client(api_key=api_key)
        self.model = config.get("model", self.DEFAULT_MODEL)
        self.temperature = config.get("temperature", 0.7)
        self.max_retries = config.get("max_retries", 3)

    async def choose_action(
        self,
        observation: PlayerObservation,
        valid_actions: list[ActionType],
        context: ActionContext,
    ) -> GameAction:
        """Select an action using Gemini reasoning.

        Args:
            observation: Player's view of the game state.
            valid_actions: Actions currently permitted.
            context: Additional context including pending offers.

        Returns:
            GameAction with the chosen action type and payload.
        """
        prompt = self._build_prompt(observation, valid_actions, context)

        for attempt in range(self.max_retries):
            try:
                response = await self._call_gemini(prompt)
                parsed = self._parse_response(response, valid_actions)

                return GameAction(
                    round=observation.round,
                    phase=observation.phase,
                    actor_id=self.player_id,
                    actor_name=self.name,
                    action_type=parsed["action"],
                    payload=parsed.get("payload", {}),
                )
            except (json.JSONDecodeError, KeyError, ValueError):
                if attempt == self.max_retries - 1:
                    return self._fallback_action(observation, valid_actions)
                continue

        return self._fallback_action(observation, valid_actions)

    async def respond_to_offer(
        self,
        observation: PlayerObservation,
        offer: TradeOffer,
    ) -> Literal["accept", "reject", "counter"]:
        """Evaluate a trade offer using Gemini.

        Args:
            observation: Player's current view of the game.
            offer: The trade offer to evaluate.

        Returns:
            Response indicating accept, reject, or counter.
        """
        prompt = self._build_offer_prompt(observation, offer)

        try:
            response = await self._call_gemini(prompt)
            parsed = json.loads(response)
            decision = parsed.get("decision", "reject").lower()

            if decision in ("accept", "reject", "counter"):
                return decision
        except (json.JSONDecodeError, KeyError, ValueError):
            pass

        return "reject"

    async def _call_gemini(self, prompt: str) -> str:
        """Make an API call to Gemini.

        Args:
            prompt: The prompt to send to the model.

        Returns:
            The model's text response.

        Raises:
            Exception: If the API call fails.
        """
        from google.genai import types

        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=self.temperature,
                max_output_tokens=1024,
                response_mime_type="application/json",
            ),
        )
        return response.text

    def _build_prompt(
        self,
        observation: PlayerObservation,
        valid_actions: list[ActionType],
        context: ActionContext,
    ) -> str:
        """Build the prompt for action selection.

        Args:
            observation: Player's view of the game state.
            valid_actions: Actions currently permitted.
            context: Additional game context.

        Returns:
            Formatted prompt string.
        """
        role_desc = ROLE_INSTRUCTIONS[observation.own_role].format(
            victory_threshold=context.config.victory_threshold
        )

        industry = observation.all_industries.get(self.name, "Unknown")
        if hasattr(industry, "value"):
            industry = industry.value

        return SYSTEM_PROMPT_TEMPLATE.format(
            name=self.name,
            industry=industry,
            role_description=observation.own_role.value,
            round=observation.round,
            phase=observation.phase.value,
            wealth=observation.own_wealth,
            victory_threshold=context.config.victory_threshold,
            role_specific_instructions=role_desc,
            valid_actions=self._format_valid_actions(valid_actions),
        )

    def _build_offer_prompt(
        self,
        observation: PlayerObservation,
        offer: TradeOffer,
    ) -> str:
        """Build the prompt for offer evaluation.

        Args:
            observation: Player's current game view.
            offer: The offer to evaluate.

        Returns:
            Formatted prompt string.
        """
        return OFFER_EVALUATION_PROMPT.format(
            name=self.name,
            role=observation.own_role.value,
            wealth=observation.own_wealth,
            give=offer.receive,
            receive=offer.give,
        )

    def _format_valid_actions(self, valid_actions: list[ActionType]) -> str:
        """Format valid actions for the prompt.

        Args:
            valid_actions: List of permitted action types.

        Returns:
            Formatted string listing actions.
        """
        lines = []
        for action in valid_actions:
            lines.append(f"- {action.value}")
        return "\n".join(lines)

    def _parse_response(
        self,
        response: str,
        valid_actions: list[ActionType],
    ) -> dict:
        """Parse the model's JSON response.

        Args:
            response: Raw response text from the model.
            valid_actions: List of permitted actions for validation.

        Returns:
            Parsed dictionary with action and payload.

        Raises:
            ValueError: If action is not in valid_actions.
            json.JSONDecodeError: If response is not valid JSON.
        """
        parsed = json.loads(response)
        action_str = parsed["action"]
        action = ActionType(action_str)

        if action not in valid_actions:
            raise ValueError(f"Action {action} not in valid actions")

        return {
            "action": action,
            "payload": parsed.get("payload", {}),
        }

    def _fallback_action(
        self,
        observation: PlayerObservation,
        valid_actions: list[ActionType],
    ) -> GameAction:
        """Create a safe fallback action on failure.

        Args:
            observation: Player's current game view.
            valid_actions: List of permitted actions.

        Returns:
            A PASS action if available, otherwise first valid action.
        """
        if ActionType.PASS in valid_actions:
            action = ActionType.PASS
        else:
            action = valid_actions[0]

        return GameAction(
            round=observation.round,
            phase=observation.phase,
            actor_id=self.player_id,
            actor_name=self.name,
            action_type=action,
            payload={},
        )
