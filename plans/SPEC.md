# Society: Implementation Specification

**Version:** 1.1  
**Date:** January 2026  
**Document Type:** Technical Implementation Specification  
**Companion Document:** `RULES.md` (Formal Game Specification)

---

## 1. Overview

This document specifies the implementation of **Society** as a terminal-based application with support for human players, LLM agents, and automated game logging.

### 1.1 Reference

All game rules, state definitions, victory conditions, and terminology are defined in `RULES.md`. This document assumes familiarity with that specification and references it using the notation `[RULES §X.Y]` for specific sections.

### 1.2 Implementation Goals

| Goal | Description |
|------|-------------|
| **Playability** | Fully functional TUI supporting mixed human/AI players |
| **Extensibility** | Clean interfaces for adding new agent types |
| **Observability** | Comprehensive logging for analysis and replay |
| **Reproducibility** | Seeded randomness, complete state serialization |

### 1.3 Code Style Requirements

| Requirement | Standard |
|-------------|----------|
| **Docstrings** | Google style, required for all public functions and classes |
| **Comments** | No inline comments; code should be self-documenting |
| **Formatting** | Black (line length 88) |
| **Linting** | Ruff with strict ruleset |
| **Type Hints** | Required for all function signatures; validated by mypy |

---

## 2. Technology Stack

### 2.1 Core Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `python` | ≥3.11 | Runtime (requires modern typing features) |
| `typer` | ≥0.9.0 | CLI framework and command structure |
| `rich` | ≥13.0 | Terminal UI rendering |
| `pydantic` | ≥2.0 | Data modeling and validation |
| `sqlite3` | stdlib | Game log persistence |
| `google-genai` | ≥1.0.0 | Gemini API for LLM agents |

### 2.2 Development Dependencies

| Package | Purpose |
|---------|---------|
| `pytest` | Testing framework |
| `pytest-asyncio` | Async test support |
| `pytest-cov` | Coverage reporting |
| `black` | Code formatting |
| `ruff` | Linting and import sorting |
| `mypy` | Static type checking |

### 2.3 Project Management

This project uses **uv** for dependency management and virtual environment handling.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh

uv sync

uv run society play

uv run pytest

uv run mypy src/

uv run black src/ tests/
uv run ruff check --fix src/ tests/
```

---

## 3. Project Structure

```
society/
├── pyproject.toml
├── uv.lock
├── README.md
├── RULES.md
├── SPEC.md
│
├── src/
│   └── society/
│       ├── __init__.py
│       ├── __main__.py
│       │
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── commands/
│       │   │   ├── __init__.py
│       │   │   ├── play.py
│       │   │   ├── replay.py
│       │   │   └── config.py
│       │   └── prompts.py
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── models.py
│       │   ├── state.py
│       │   ├── engine.py
│       │   ├── events.py
│       │   └── validation.py
│       │
│       ├── agents/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── human.py
│       │   ├── random_agent.py
│       │   └── llm/
│       │       ├── __init__.py
│       │       ├── base.py
│       │       ├── gemini.py
│       │       └── prompts.py
│       │
│       ├── god/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── random_god.py
│       │   ├── human_god.py
│       │   └── llm_god.py
│       │
│       ├── ui/
│       │   ├── __init__.py
│       │   ├── renderer.py
│       │   ├── components.py
│       │   ├── layouts.py
│       │   └── themes.py
│       │
│       ├── persistence/
│       │   ├── __init__.py
│       │   ├── database.py
│       │   ├── schemas.py
│       │   └── export.py
│       │
│       └── utils/
│           ├── __init__.py
│           ├── logging.py
│           └── random.py
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_models.py
│   ├── test_engine.py
│   ├── test_agents.py
│   └── test_persistence.py
│
└── data/
    ├── events.json
    └── games.db
```

---

## 4. Data Models

All models use Pydantic v2 for validation, serialization, and JSON schema generation.

### 4.1 Enumerations

```python
"""Core enumeration types for the Society game.

This module defines all enumerated types used throughout the game,
corresponding to definitions in RULES.md.
"""

from enum import Enum


class Phase(str, Enum):
    """Game phases as defined in [RULES §4.2]."""

    SETUP = "setup"
    MARKET = "market"
    NEGOTIATION = "negotiation"
    RESOLUTION = "resolution"
    DECLARATION = "declaration"
    CHALLENGE_PENDING = "challenge_pending"
    TERMINAL = "terminal"


class Role(str, Enum):
    """Player roles as defined in [RULES §3.3]."""

    CITIZEN = "citizen"
    HPV_CARRIER = "hpv_carrier"
    COMMUNIST = "communist"


class Industry(str, Enum):
    """Industries as defined in [RULES §3.2]."""

    LUMBER = "lumber"
    ELECTRICITY = "electricity"
    SEWAGE = "sewage"
    POLITICS = "politics"
    CRYPTOCURRENCY = "cryptocurrency"
    AGRICULTURE = "agriculture"
    PHARMACEUTICALS = "pharmaceuticals"
    ENTERTAINMENT = "entertainment"


class VictoryType(str, Enum):
    """Victory conditions as defined in [RULES §7]."""

    STANDARD = "standard"
    CHALLENGE = "challenge"
    HPV = "hpv"
    COMMUNIST_UPSET = "communist_upset"


class ActionType(str, Enum):
    """Player action types as defined in [RULES §10.3]."""

    PROPOSE_OFFER = "propose_offer"
    ACCEPT_OFFER = "accept_offer"
    REJECT_OFFER = "reject_offer"
    COUNTER_OFFER = "counter_offer"
    PASS = "pass"
    DECLARE = "declare"
    CHALLENGE = "challenge"
    SELECT_EVENT = "select_event"


class AgentType(str, Enum):
    """Agent implementation types."""

    HUMAN = "human"
    RANDOM = "random"
    LLM_GEMINI = "llm_gemini"


class GodMode(str, Enum):
    """God player selection modes."""

    HUMAN = "human"
    RANDOM = "random"
    LLM = "llm"
```

### 4.2 Core Game Models

```python
"""Core game models using Pydantic for validation and serialization.

All models correspond to state definitions in [RULES §4].
"""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class PlayerConfig(BaseModel):
    """Configuration for initializing a player.

    Attributes:
        id: Unique identifier for the player.
        name: Display name for the player.
        agent_type: Type of agent controlling this player.
        agent_config: Additional configuration for the agent.
    """

    id: UUID = Field(default_factory=uuid4)
    name: str
    agent_type: AgentType
    agent_config: dict = Field(default_factory=dict)


class Player(BaseModel):
    """Runtime player state as defined in [RULES §4.1].

    Attributes:
        id: Unique identifier for the player.
        name: Display name for the player.
        industry: Assigned industry for market events.
        wealth: Current block count.
        role: Secret role assignment.
        infected: HPV infection status.
        announced_hpv: Whether infection is publicly known.
        agent_type: Type of agent controlling this player.
    """

    id: UUID
    name: str
    industry: Industry
    wealth: int = Field(ge=0)
    role: Role = Role.CITIZEN
    infected: bool = False
    announced_hpv: bool = False
    agent_type: AgentType

    model_config = {"frozen": False}


class TradeOffer(BaseModel):
    """Trade offer structure as defined in [RULES §6.2.2].

    Attributes:
        id: Unique identifier for the offer.
        proposer_id: Player ID of the offer creator.
        recipient_id: Player ID of the intended recipient.
        give: Number of blocks the proposer will give.
        receive: Number of blocks the proposer will receive.
        status: Current state of the offer.
        created_at: Timestamp of offer creation.
        responded_at: Timestamp of response, if any.
    """

    id: UUID = Field(default_factory=uuid4)
    proposer_id: UUID
    recipient_id: UUID
    give: int = Field(ge=0)
    receive: int = Field(ge=0)
    status: str = "pending"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    responded_at: Optional[datetime] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate that status is one of the allowed values.

        Args:
            v: The status value to validate.

        Returns:
            The validated status value.

        Raises:
            ValueError: If status is not a valid option.
        """
        allowed = {"pending", "accepted", "rejected", "countered", "expired"}
        if v not in allowed:
            raise ValueError(f"Status must be one of {allowed}")
        return v


class MarketEvent(BaseModel):
    """Market event structure as defined in [RULES §5.1].

    Attributes:
        id: Unique identifier for the event.
        target_industry: Industry affected by this event.
        demand_multiplier: Flavor value for trade guidance.
        house_allocation: Blocks God will add to target player.
        description: Narrative description of the event.
        flavor_text: Optional additional narrative text.
    """

    id: str
    target_industry: Industry
    demand_multiplier: float = Field(ge=0)
    house_allocation: int = Field(ge=0)
    description: str
    flavor_text: Optional[str] = None


class GameConfig(BaseModel):
    """Game configuration parameters as defined in [RULES §9].

    Attributes:
        victory_threshold: Blocks needed to declare victory.
        god_reserve: Initial house block count.
        negotiation_rounds: Sub-rounds per negotiation phase.
        max_rounds: Maximum rounds before forced termination.
        enforce_target_trading: Only allow trades with target industry.
        public_wealth: Make all wealth values visible.
        hidden_house_allocation: Hide house block amounts from players.
        infection_announced_on_spread: Announce infection when spread.
        allow_gifts: Permit one-sided transfers.
        challenge_penalty_blocks: Blocks lost on failed challenge.
        min_starting_wealth: Minimum initial wealth per player.
        max_starting_wealth: Maximum initial wealth per player.
        random_seed: Seed for reproducible randomness.
    """

    victory_threshold: int = Field(default=30, ge=20, le=50)
    god_reserve: int = Field(default=15, ge=10, le=30)
    negotiation_rounds: int = Field(default=3, ge=1, le=5)
    max_rounds: int = Field(default=50, ge=10)

    enforce_target_trading: bool = False
    public_wealth: bool = False
    hidden_house_allocation: bool = True
    infection_announced_on_spread: bool = False
    allow_gifts: bool = False
    challenge_penalty_blocks: int = Field(default=5, ge=0)

    min_starting_wealth: int = Field(default=5, ge=1)
    max_starting_wealth: int = Field(default=10, le=25)
    random_seed: Optional[int] = None


class GodState(BaseModel):
    """God player state.

    Attributes:
        mode: How the God player is controlled.
        agent_config: Configuration for God agent.
        house_reserve: Remaining blocks in God's reserve.
        events_played: List of event IDs already used.
    """

    mode: GodMode
    agent_config: dict = Field(default_factory=dict)
    house_reserve: int
    events_played: list[str] = Field(default_factory=list)


class ActionContext(BaseModel):
    """Context provided to agents for decision making.

    Attributes:
        config: Current game configuration.
        current_declarant: Name of player who declared, if any.
        available_partners: Names of valid trade partners.
    """

    config: GameConfig
    current_declarant: Optional[str] = None
    available_partners: list[str] = Field(default_factory=list)
```

### 4.3 Game State Model

```python
"""Game state management.

This module contains the GameState model which serves as the single
source of truth for all game state, as defined in [RULES §4.1].
"""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, computed_field


class GameState(BaseModel):
    """Complete game state as defined in [RULES §4.1].

    This is the single source of truth for the game. All state mutations
    go through GameEngine methods.

    Attributes:
        game_id: Unique identifier for this game.
        created_at: Timestamp of game creation.
        round: Current round number.
        phase: Current phase within the round.
        players: List of all player states.
        god: God player state.
        config: Game configuration.
        current_event: Active market event, if any.
        pending_offers: Offers awaiting response.
        accepted_offers: Offers accepted this round.
        negotiation_sub_round: Current sub-round in negotiation.
        current_declarant: Player who has declared, if any.
        challenger: Player who has challenged, if any.
        is_terminal: Whether the game has ended.
        victory_type: Type of victory achieved, if terminal.
        winners: List of winning player IDs.
        action_history: Complete log of game actions.
    """

    game_id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    round: int = Field(default=1, ge=1)
    phase: Phase = Phase.SETUP
    players: list[Player] = Field(default_factory=list)
    god: GodState
    config: GameConfig

    current_event: Optional[MarketEvent] = None
    pending_offers: list[TradeOffer] = Field(default_factory=list)
    accepted_offers: list[TradeOffer] = Field(default_factory=list)
    negotiation_sub_round: int = Field(default=0)

    current_declarant: Optional[UUID] = None
    challenger: Optional[UUID] = None

    is_terminal: bool = False
    victory_type: Optional[VictoryType] = None
    winners: list[UUID] = Field(default_factory=list)

    action_history: list["GameAction"] = Field(default_factory=list)

    @computed_field
    @property
    def player_count(self) -> int:
        """Return the number of players in the game."""
        return len(self.players)

    @computed_field
    @property
    def all_infected(self) -> bool:
        """Return True if all players are infected with HPV."""
        return all(p.infected for p in self.players)

    def get_player(self, player_id: UUID) -> Optional[Player]:
        """Retrieve a player by their ID.

        Args:
            player_id: The UUID of the player to find.

        Returns:
            The Player object if found, None otherwise.
        """
        return next((p for p in self.players if p.id == player_id), None)

    def get_player_by_industry(self, industry: Industry) -> Optional[Player]:
        """Retrieve a player by their assigned industry.

        Args:
            industry: The industry to search for.

        Returns:
            The Player object if found, None otherwise.
        """
        return next((p for p in self.players if p.industry == industry), None)
```

### 4.4 Action and Observation Models

```python
"""Action and observation models for agent interfaces.

These models define the information flow between the game engine
and player agents, enforcing information hiding per [RULES §11].
"""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class GameAction(BaseModel):
    """Represents any action taken during the game.

    Used for history tracking, logging, and replay functionality.

    Attributes:
        id: Unique identifier for the action.
        timestamp: When the action occurred.
        round: Round number when action was taken.
        phase: Game phase when action was taken.
        actor_id: Player ID who took the action, None for system.
        actor_name: Display name of the actor.
        action_type: Type of action taken.
        payload: Action-specific parameters.
        success: Whether the action succeeded.
        error_message: Error description if action failed.
        state_delta: State changes caused by this action.
    """

    id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    round: int
    phase: Phase
    actor_id: Optional[UUID]
    actor_name: str
    action_type: ActionType
    payload: dict = Field(default_factory=dict)

    success: bool = True
    error_message: Optional[str] = None
    state_delta: dict = Field(default_factory=dict)


class PlayerObservation(BaseModel):
    """What a specific player can see, as defined in [RULES §11].

    Generated from GameState for each player's perspective,
    enforcing information hiding rules.

    Attributes:
        round: Current round number.
        phase: Current game phase.
        current_event_description: Event narrative if active.
        target_industry: Industry targeted by current event.
        all_industries: Mapping of player names to industries.
        announced_hpv: Mapping of player names to announced status.
        own_wealth: This player's block count.
        own_role: This player's secret role.
        own_infected: This player's infection status.
        all_wealth: All wealth values if public_wealth enabled.
        incoming_offers: Offers received by this player.
        outgoing_offers: Offers sent by this player.
        public_trade_history: History of accepted trades.
        declaration_history: History of declarations and challenges.
    """

    round: int
    phase: Phase
    current_event_description: Optional[str]
    target_industry: Optional[Industry]
    all_industries: dict[str, Industry]
    announced_hpv: dict[str, bool]

    own_wealth: int
    own_role: Role
    own_infected: bool

    all_wealth: Optional[dict[str, int]] = None

    incoming_offers: list[TradeOffer]
    outgoing_offers: list[TradeOffer]

    public_trade_history: list[dict]
    declaration_history: list[dict]


class GodObservation(BaseModel):
    """God's complete view of the game state per [RULES §11.2].

    God has perfect information about all game state.

    Attributes:
        round: Current round number.
        phase: Current game phase.
        all_players: Complete player state list.
        house_reserve: Remaining house blocks.
        available_events: Events that can be selected.
        infection_status: All infection states.
        role_assignments: All role assignments.
        action_history: Complete action log.
    """

    round: int
    phase: Phase
    all_players: list[Player]
    house_reserve: int
    available_events: list[MarketEvent]
    infection_status: dict[str, bool]
    role_assignments: dict[str, Role]
    action_history: list[GameAction]
```

---

## 5. Agent System

### 5.1 Base Agent Interface

```python
"""Base agent interface for Society players.

All player agents must implement this interface to participate
in the game. Agents receive observations and return actions
without direct access to game state.
"""

from abc import ABC, abstractmethod
from typing import Literal
from uuid import UUID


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
```

### 5.2 Gemini LLM Agent

```python
"""Gemini-powered LLM agent implementation.

This module provides an agent that uses Google's Gemini API
to make game decisions through natural language reasoning.
"""

import json
from typing import Literal
from uuid import UUID

from google import genai
from google.genai import types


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

        api_key = config.get("api_key")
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

        return SYSTEM_PROMPT_TEMPLATE.format(
            name=self.name,
            industry=observation.all_industries.get(self.name, "Unknown"),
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
        return f"""
You are {self.name} in the game Society.
Your role: {observation.own_role.value}
Your wealth: {observation.own_wealth} blocks

You received a trade offer:
- You give: {offer.receive} blocks
- You receive: {offer.give} blocks

Should you accept, reject, or counter this offer?

Respond with JSON:
{{"reasoning": "...", "decision": "accept|reject|counter"}}
"""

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
```

### 5.3 LLM Prompt Templates

```python
"""Prompt templates for LLM agents.

Contains system prompts and role-specific instructions for
guiding LLM behavior in the Society game.
"""

SYSTEM_PROMPT_TEMPLATE = """
You are playing a game called "Society". You are {name}, assigned to the {industry} industry.

YOUR ROLE: {role_description}

GAME STATE:
- Round: {round}
- Phase: {phase}
- Your wealth: {wealth} blocks
- Victory requires: {victory_threshold} blocks

{role_specific_instructions}

VALID ACTIONS THIS TURN:
{valid_actions}

Respond with a JSON object containing:
{{
    "reasoning": "Brief explanation of your decision",
    "action": "action_type from the valid actions list",
    "payload": {{}}
}}

For PROPOSE_OFFER, include in payload:
{{
    "recipient_name": "player name",
    "give": number_of_blocks_to_give,
    "receive": number_of_blocks_to_receive
}}

For DECLARE, include:
{{
    "confirmed": true
}}

For CHALLENGE, include:
{{
    "target": "declarant name"
}}
"""

ROLE_INSTRUCTIONS: dict[Role, str] = {
    Role.CITIZEN: (
        "Your goal is to reach {victory_threshold} blocks before anyone else. "
        "Trade strategically to accumulate wealth while avoiding overpaying."
    ),
    Role.HPV_CARRIER: (
        "You are secretly the HPV Carrier. You are infected.\n"
        "If you trade with someone, they become infected (but won't know it).\n"
        "If ALL players become infected, you win (along with God).\n"
        "Strategy: Try to trade with everyone while appearing normal. "
        "Accept trades even if slightly unfavorable to maximize contact."
    ),
    Role.COMMUNIST: (
        "You are secretly the Communist.\n"
        "If someone else wins, but YOU have the LEAST blocks, you win instead "
        "(along with God).\n"
        "Strategy: Shed blocks without being obvious about it. Make trades "
        "that appear reasonable but leave you with less. Avoid winning."
    ),
}
```

### 5.4 Gemini God Agent

```python
"""Gemini-powered God agent implementation.

Provides strategic God behavior using the Gemini API.
"""

import json
import random

from google import genai
from google.genai import types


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

        api_key = config.get("api_key")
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
        prompt = self._build_event_prompt(observation, available_events)

        try:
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
            infected_str = "infected" if observation.infection_status[player.name] else "healthy"
            player_info.append(
                f"- {player.name}: {player.industry.value}, "
                f"{player.wealth} blocks, {infected_str}"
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

Available events:
{newline.join(event_info)}

Consider:
1. Who is closest to winning?
2. Who might benefit from attention?
3. What would create interesting trade dynamics?

Respond with JSON:
{{"reasoning": "...", "event_id": "selected_event_id"}}
"""
```

---

## 6. Persistence Layer

### 6.1 Database Schema

```python
"""SQLite database operations for game persistence.

Provides storage and retrieval of complete game records
including action logs for replay functionality.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    completed_at TEXT,
    config JSON NOT NULL,
    player_count INTEGER NOT NULL,
    god_mode TEXT NOT NULL,
    rounds_played INTEGER DEFAULT 0,
    victory_type TEXT,
    winners JSON,
    final_state JSON,
    metadata JSON
);

CREATE TABLE IF NOT EXISTS actions (
    id TEXT PRIMARY KEY,
    game_id TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    timestamp TEXT NOT NULL,
    round INTEGER NOT NULL,
    phase TEXT NOT NULL,
    actor_id TEXT,
    actor_name TEXT NOT NULL,
    action_type TEXT NOT NULL,
    payload JSON,
    success INTEGER NOT NULL DEFAULT 1,
    error_message TEXT,
    state_delta JSON,
    FOREIGN KEY (game_id) REFERENCES games(id)
);

CREATE INDEX IF NOT EXISTS idx_actions_game_sequence 
ON actions(game_id, sequence);

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY
);
"""


class GameDatabase:
    """SQLite database for game persistence.

    Attributes:
        db_path: Path to the SQLite database file.
    """

    def __init__(self, db_path: Path = Path("data/games.db")) -> None:
        """Initialize the database connection.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _init_schema(self) -> None:
        """Initialize the database schema."""
        with self._connection() as conn:
            conn.executescript(SCHEMA)

            cursor = conn.execute(
                "SELECT version FROM schema_version LIMIT 1"
            )
            row = cursor.fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO schema_version (version) VALUES (?)",
                    (SCHEMA_VERSION,),
                )

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Create a database connection context.

        Yields:
            SQLite connection with row factory configured.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def create_game(self, state: GameState) -> str:
        """Insert a new game record.

        Args:
            state: Initial game state.

        Returns:
            The game ID as a string.
        """
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO games 
                (id, created_at, config, player_count, god_mode, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(state.game_id),
                    state.created_at.isoformat(),
                    state.config.model_dump_json(),
                    state.player_count,
                    state.god.mode.value,
                    json.dumps({
                        "players": [
                            {
                                "id": str(p.id),
                                "name": p.name,
                                "industry": p.industry.value,
                            }
                            for p in state.players
                        ]
                    }),
                ),
            )
        return str(state.game_id)

    def log_action(
        self,
        game_id: str,
        action: GameAction,
        sequence: int,
    ) -> None:
        """Insert an action into the log.

        Args:
            game_id: The game this action belongs to.
            action: The action to log.
            sequence: Sequence number for ordering.
        """
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO actions 
                (id, game_id, sequence, timestamp, round, phase, actor_id, 
                 actor_name, action_type, payload, success, error_message, 
                 state_delta)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(action.id),
                    game_id,
                    sequence,
                    action.timestamp.isoformat(),
                    action.round,
                    action.phase.value,
                    str(action.actor_id) if action.actor_id else None,
                    action.actor_name,
                    action.action_type.value,
                    json.dumps(action.payload),
                    1 if action.success else 0,
                    action.error_message,
                    json.dumps(action.state_delta),
                ),
            )

    def complete_game(self, state: GameState) -> None:
        """Update a game record with final state.

        Args:
            state: Final game state.
        """
        with self._connection() as conn:
            conn.execute(
                """
                UPDATE games 
                SET completed_at = ?,
                    rounds_played = ?,
                    victory_type = ?,
                    winners = ?,
                    final_state = ?
                WHERE id = ?
                """,
                (
                    datetime.utcnow().isoformat(),
                    state.round,
                    state.victory_type.value if state.victory_type else None,
                    json.dumps([str(w) for w in state.winners]),
                    state.model_dump_json(),
                    str(state.game_id),
                ),
            )

    def get_game(self, game_id: str) -> Optional[dict]:
        """Retrieve a game record by ID.

        Args:
            game_id: The game ID to look up.

        Returns:
            Game record as a dictionary, or None if not found.
        """
        with self._connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM games WHERE id = ?",
                (game_id,),
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
        return None

    def get_actions(self, game_id: str) -> list[dict]:
        """Retrieve all actions for a game.

        Args:
            game_id: The game ID to get actions for.

        Returns:
            List of action records ordered by sequence.
        """
        with self._connection() as conn:
            cursor = conn.execute(
                """
                SELECT * FROM actions 
                WHERE game_id = ? 
                ORDER BY sequence
                """,
                (game_id,),
            )
            return [dict(row) for row in cursor.fetchall()]

    def list_games(self, limit: int = 10) -> list[dict]:
        """List recent games.

        Args:
            limit: Maximum number of games to return.

        Returns:
            List of game summary records.
        """
        with self._connection() as conn:
            cursor = conn.execute(
                """
                SELECT id, created_at, completed_at, player_count, 
                       god_mode, rounds_played, victory_type
                FROM games 
                ORDER BY created_at DESC 
                LIMIT ?
                """,
                (limit,),
            )
            return [dict(row) for row in cursor.fetchall()]
```

---

## 7. Configuration

### 7.1 pyproject.toml

```toml
[project]
name = "society"
version = "0.1.0"
description = "A game of economics, deception, and papillomaviruses"
readme = "README.md"
requires-python = ">=3.11"
license = { text = "MIT" }
authors = [{ name = "Your Name", email = "you@example.com" }]
keywords = ["game", "simulation", "tui"]

dependencies = [
    "typer>=0.9.0",
    "rich>=13.0.0",
    "pydantic>=2.0.0",
    "google-genai>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.0.0",
    "black>=24.0.0",
    "ruff>=0.3.0",
    "mypy>=1.8.0",
]

[project.scripts]
society = "society.cli.app:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.black]
line-length = 88
target-version = ["py311"]

[tool.ruff]
line-length = 88
target-version = "py311"

[tool.ruff.lint]
select = [
    "E",
    "W",
    "F",
    "I",
    "B",
    "C4",
    "UP",
    "ARG",
    "SIM",
    "TCH",
    "PTH",
    "ERA",
    "PL",
    "RUF",
]
ignore = [
    "PLR0913",
    "PLR2004",
]

[tool.ruff.lint.isort]
known-first-party = ["society"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
disallow_untyped_decorators = true
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true

[[tool.mypy.overrides]]
module = ["google.*"]
ignore_missing_imports = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-v --cov=society --cov-report=term-missing"

[tool.coverage.run]
source = ["src/society"]
branch = true

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "raise AssertionError",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
]
```

### 7.2 Environment Variables

```bash
GOOGLE_API_KEY=your-gemini-api-key
SOCIETY_DB_PATH=./data/games.db
SOCIETY_DEFAULT_PLAYERS=4
SOCIETY_DEFAULT_GOD_MODE=random
SOCIETY_VERBOSE=false
```

---

## 8. Development Workflow

### 8.1 Initial Setup

```bash
git clone https://github.com/user/society.git
cd society

uv sync --all-extras

uv run society --help
```

### 8.2 Development Commands

```bash
uv run black src/ tests/

uv run ruff check src/ tests/
uv run ruff check --fix src/ tests/

uv run mypy src/

uv run pytest

uv run pytest --cov=society --cov-report=html
```

### 8.3 Pre-commit Hook

```bash
#!/bin/bash
set -e

uv run black --check src/ tests/
uv run ruff check src/ tests/
uv run mypy src/
uv run pytest -x
```

---

## 9. Running the Game

```bash
uv run society play

uv run society play --human "Alice" --players 4

uv run society play --god human --players 5

uv run society play --seed 42 --verbose

uv run society history --limit 20

uv run society replay <game-id> --speed 2.0

uv run society export <game-id> --output game.json
```

---

## Document History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | January 2026 | Initial implementation specification |
| 1.1 | January 2026 | Updated to Gemini API, uv, black/ruff, Google docstrings |

---

*End of Specification*
