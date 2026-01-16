"""Game state and related models using Pydantic for validation.

This module contains all Pydantic models that represent game state,
corresponding to state definitions in [RULES §4].
"""

from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, computed_field, field_validator

from society.core.models import (
    ActionType,
    AgentType,
    GodMode,
    Industry,
    Phase,
    Role,
    VictoryType,
)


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
    responded_at: datetime | None = None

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
    flavor_text: str | None = None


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
    random_seed: int | None = None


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
    current_declarant: str | None = None
    available_partners: list[str] = Field(default_factory=list)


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
    actor_id: UUID | None
    actor_name: str
    action_type: ActionType
    payload: dict = Field(default_factory=dict)

    success: bool = True
    error_message: str | None = None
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
    current_event_description: str | None
    target_industry: Industry | None
    all_industries: dict[str, Industry]
    announced_hpv: dict[str, bool]

    own_wealth: int
    own_role: Role
    own_infected: bool

    all_wealth: dict[str, int | None] = None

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

    current_event: MarketEvent | None = None
    pending_offers: list[TradeOffer] = Field(default_factory=list)
    accepted_offers: list[TradeOffer] = Field(default_factory=list)
    negotiation_sub_round: int = Field(default=0)

    current_declarant: UUID | None = None
    challenger: UUID | None = None

    is_terminal: bool = False
    victory_type: VictoryType | None = None
    winners: list[UUID] = Field(default_factory=list)

    action_history: list[GameAction] = Field(default_factory=list)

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

    def get_player(self, player_id: UUID) -> Player | None:
        """Retrieve a player by their ID.

        Args:
            player_id: The UUID of the player to find.

        Returns:
            The Player object if found, None otherwise.
        """
        return next((p for p in self.players if p.id == player_id), None)

    def get_player_by_industry(self, industry: Industry) -> Player | None:
        """Retrieve a player by their assigned industry.

        Args:
            industry: The industry to search for.

        Returns:
            The Player object if found, None otherwise.
        """
        return next((p for p in self.players if p.industry == industry), None)

    def get_player_by_name(self, name: str) -> Player | None:
        """Retrieve a player by their name.

        Args:
            name: The player name to search for.

        Returns:
            The Player object if found, None otherwise.
        """
        return next((p for p in self.players if p.name == name), None)
