"""Game engine implementing the Society state machine and rules.

This module contains the GameEngine class which manages all game state
transitions and rule enforcement according to RULES.md.
"""

from uuid import UUID

from society.core.events import get_available_events, load_events
from society.core.models import Industry, Phase, Role, VictoryType
from society.core.state import (
    GameConfig,
    GameState,
    GodState,
    MarketEvent,
    Player,
    PlayerConfig,
    TradeOffer,
)
from society.core.validation import (
    check_block_conservation,
    get_total_blocks,
    is_communist_winner,
    validate_declaration,
    validate_trade_offer,
)
from society.utils.random import SeededRandom


class GameEngine:
    """Core game engine managing state and rules.

    The engine is responsible for initializing games, validating actions,
    executing state transitions, and determining victory conditions.

    Attributes:
        state: The current game state.
        rng: Seeded random number generator.
        all_events: List of all available market events.
        total_blocks: Total blocks for conservation checking.
    """

    def __init__(self, config: GameConfig, god_mode: str = "random") -> None:
        """Initialize a new game engine.

        Args:
            config: Game configuration parameters.
            god_mode: Mode for God player ("human", "random", or "llm").
        """
        self.rng = SeededRandom(config.random_seed)
        self.all_events = load_events()

        from society.core.models import GodMode

        self.state = GameState(
            config=config,
            god=GodState(
                mode=GodMode(god_mode),
                house_reserve=config.god_reserve,
            ),
        )
        self.total_blocks = 0

    def initialize_game(
        self,
        player_configs: list[PlayerConfig],
        initial_wealth: list[int | None] = None,
    ) -> None:
        """Initialize game state with players and assign roles.

        This implements the Setup phase [RULES §10.2].

        Args:
            player_configs: Configuration for each player.
            initial_wealth: Optional wealth values (one per player). If None, randomized.

        Raises:
            ValueError: If player count is invalid.
        """
        if len(player_configs) < 3 or len(player_configs) > 8:
            raise ValueError("Game requires 3-8 players")

        if initial_wealth is None:
            initial_wealth = [
                self.rng.randint(
                    self.state.config.min_starting_wealth,
                    self.state.config.max_starting_wealth,
                )
                for _ in player_configs
            ]

        industries = self._assign_industries(len(player_configs))
        roles = self._assign_roles(len(player_configs))

        for i, (player_config, industry, role, wealth) in enumerate(
            zip(player_configs, industries, roles, initial_wealth)
        ):
            player = Player(
                id=player_config.id,
                name=player_config.name,
                industry=industry,
                wealth=wealth,
                role=role,
                agent_type=player_config.agent_type,
            )
            self.state.players.append(player)

        if (
            len(self.state.players) > 0
            and self.state.players[0].role == Role.HPV_CARRIER
        ):
            hpv_carrier = next(
                (p for p in self.state.players if p.role == Role.HPV_CARRIER),
                None,
            )
            if hpv_carrier:
                hpv_carrier.infected = True

        for player in self.state.players:
            if player.role == Role.HPV_CARRIER:
                player.infected = True
                break

        self.total_blocks = get_total_blocks(self.state)
        self.state.phase = Phase.MARKET

    def _assign_industries(self, player_count: int) -> list[Industry]:
        """Assign industries to players.

        Args:
            player_count: Number of players.

        Returns:
            List of industries, one per player.
        """
        base_industries = [
            Industry.LUMBER,
            Industry.ELECTRICITY,
            Industry.SEWAGE,
            Industry.POLITICS,
            Industry.CRYPTOCURRENCY,
        ]

        extra_industries = [
            Industry.AGRICULTURE,
            Industry.PHARMACEUTICALS,
            Industry.ENTERTAINMENT,
        ]

        if player_count <= 5:
            industries = base_industries[:player_count]
        else:
            industries = base_industries + extra_industries[: player_count - 5]

        self.rng.shuffle(industries)
        return industries

    def _assign_roles(self, player_count: int) -> list[Role]:
        """Assign roles to players.

        Exactly one HPV Carrier and one Communist (if player_count >= 3).
        [RULES §3.3.2]

        Args:
            player_count: Number of players.

        Returns:
            List of roles, one per player.
        """
        roles = [Role.CITIZEN] * player_count

        if player_count >= 3:
            indices = list(range(player_count))
            self.rng.shuffle(indices)
            roles[indices[0]] = Role.HPV_CARRIER
            roles[indices[1]] = Role.COMMUNIST
        elif player_count == 2:
            indices = list(range(player_count))
            self.rng.shuffle(indices)
            roles[indices[0]] = Role.HPV_CARRIER

        return roles

    def apply_event(self, event: MarketEvent) -> None:
        """Apply a market event to the game state.

        This implements the Market phase [RULES §6.2.1].

        Args:
            event: The market event to apply.

        Raises:
            ValueError: If not in MARKET phase.
        """
        if self.state.phase != Phase.MARKET:
            raise ValueError(f"Cannot apply event in phase {self.state.phase}")

        self.state.current_event = event
        self.state.god.events_played.append(event.id)
        self.state.phase = Phase.NEGOTIATION
        self.state.negotiation_sub_round = 0
        self.state.pending_offers.clear()
        self.state.accepted_offers.clear()

    def propose_trade(
        self,
        proposer_id: UUID,
        recipient_id: UUID,
        give: int,
        receive: int,
    ) -> tuple[bool, str | None, TradeOffer | None]:
        """Create a new trade offer.

        Args:
            proposer_id: ID of player making the offer.
            recipient_id: ID of player receiving the offer.
            give: Blocks proposer will give.
            receive: Blocks proposer will receive.

        Returns:
            Tuple of (success, error_message, offer). If successful, offer is created.
        """
        proposer = self.state.get_player(proposer_id)
        recipient = self.state.get_player(recipient_id)

        if not proposer or not recipient:
            return False, "Invalid player ID", None

        offer = TradeOffer(
            proposer_id=proposer_id,
            recipient_id=recipient_id,
            give=give,
            receive=receive,
        )

        is_valid, error = validate_trade_offer(
            offer, proposer, recipient, self.state.config
        )
        if not is_valid:
            return False, error, None

        if self.state.config.enforce_target_trading:
            from society.core.validation import can_target_industry_trade

            target_industry = (
                self.state.current_event.target_industry
                if self.state.current_event
                else None
            )
            if not can_target_industry_trade(proposer, recipient, target_industry):
                return (
                    False,
                    "Must trade with target industry player",
                    None,
                )

        self.state.pending_offers.append(offer)
        return True, None, offer

    def respond_to_offer(
        self,
        offer_id: UUID,
        response: str,
    ) -> tuple[bool, str | None]:
        """Respond to a trade offer.

        Args:
            offer_id: ID of the offer to respond to.
            response: "accept", "reject", or "counter".

        Returns:
            Tuple of (success, error_message).
        """
        offer = next((o for o in self.state.pending_offers if o.id == offer_id), None)
        if not offer:
            return False, "Offer not found"

        if response == "accept":
            offer.status = "accepted"
            self.state.pending_offers.remove(offer)
            self.state.accepted_offers.append(offer)
            return True, None
        elif response == "reject":
            offer.status = "rejected"
            self.state.pending_offers.remove(offer)
            return True, None
        elif response == "counter":
            offer.status = "countered"
            self.state.pending_offers.remove(offer)
            return True, None
        else:
            return False, f"Invalid response: {response}"

    def advance_negotiation(self) -> None:
        """Advance to next negotiation sub-round or resolution phase.

        Implements negotiation round progression [RULES §6.2.2].
        """
        if self.state.phase != Phase.NEGOTIATION:
            return

        self.state.negotiation_sub_round += 1

        if self.state.negotiation_sub_round >= self.state.config.negotiation_rounds:
            self.state.phase = Phase.RESOLUTION

    def execute_trades(self) -> None:
        """Execute all accepted trades and update player wealth.

        This implements trade resolution [RULES §13.2].

        Raises:
            ValueError: If not in RESOLUTION phase.
        """
        if self.state.phase != Phase.RESOLUTION:
            raise ValueError(f"Cannot execute trades in phase {self.state.phase}")

        executed_trades: list[tuple[UUID, UUID]] = []

        for offer in self.state.accepted_offers:
            proposer = self.state.get_player(offer.proposer_id)
            recipient = self.state.get_player(offer.recipient_id)

            if not proposer or not recipient:
                continue

            if proposer.wealth < offer.give or recipient.wealth < offer.receive:
                continue

            proposer.wealth -= offer.give
            proposer.wealth += offer.receive
            recipient.wealth += offer.give
            recipient.wealth -= offer.receive

            executed_trades.append((offer.proposer_id, offer.recipient_id))

        self.state.accepted_offers.clear()

        self.spread_infection(executed_trades)
        self.allocate_house_blocks()

        if not check_block_conservation(self.state, self.total_blocks):
            raise RuntimeError("Block conservation violated!")

    def spread_infection(self, trades: list[tuple[UUID, UUID]]) -> None:
        """Spread HPV infection through executed trades.

        Implements infection mechanics [RULES §13.3].

        Args:
            trades: List of (proposer_id, recipient_id) tuples for executed trades.
        """
        for proposer_id, recipient_id in trades:
            proposer = self.state.get_player(proposer_id)
            recipient = self.state.get_player(recipient_id)

            if not proposer or not recipient:
                continue

            if proposer.infected or recipient.infected:
                proposer.infected = True
                recipient.infected = True

                if self.state.config.infection_announced_on_spread:
                    proposer.announced_hpv = True
                    recipient.announced_hpv = True

    def allocate_house_blocks(self) -> None:
        """Allocate house blocks to the target industry player.

        Implements house allocation [RULES §6.2.3].
        """
        if not self.state.current_event:
            return

        target_player = self.state.get_player_by_industry(
            self.state.current_event.target_industry
        )

        if not target_player:
            return

        allocation = self.state.current_event.house_allocation
        if self.state.god.house_reserve >= allocation:
            target_player.wealth += allocation
            self.state.god.house_reserve -= allocation

    def check_victory(self) -> VictoryType | None:
        """Check all victory conditions and determine winner.

        Implements victory checking with priority [RULES §7].

        Returns:
            VictoryType if game should end, None otherwise.
        """
        if self.state.all_infected:
            return self._trigger_hpv_victory()

        if self.state.current_declarant:
            return self._check_declaration_victory()

        return None

    def _trigger_hpv_victory(self) -> VictoryType:
        """Trigger HPV victory condition.

        Returns:
            VictoryType.HPV
        """
        hpv_carrier = next(
            (p for p in self.state.players if p.role == Role.HPV_CARRIER),
            None,
        )

        self.state.is_terminal = True
        self.state.victory_type = VictoryType.HPV
        self.state.winners = [hpv_carrier.id] if hpv_carrier else []

        return VictoryType.HPV

    def _check_declaration_victory(self) -> VictoryType | None:
        """Check if a declaration results in victory.

        Returns:
            VictoryType if victory achieved, None otherwise.
        """
        if not self.state.current_declarant:
            return None

        declarant = self.state.get_player(self.state.current_declarant)
        if not declarant:
            return None

        if self.state.challenger:
            return self._process_challenge(declarant)

        is_valid, _ = validate_declaration(
            declarant,
            self.state.config.victory_threshold,
        )

        if is_valid:
            communist_wins, communist = is_communist_winner(self.state)
            if communist_wins and communist:
                self.state.is_terminal = True
                self.state.victory_type = VictoryType.COMMUNIST_UPSET
                self.state.winners = [communist.id]
                return VictoryType.COMMUNIST_UPSET
            else:
                self.state.is_terminal = True
                self.state.victory_type = VictoryType.STANDARD
                self.state.winners = [declarant.id]
                return VictoryType.STANDARD
        elif declarant.wealth < self.state.config.victory_threshold:
            declarant.wealth = max(
                0, declarant.wealth - self.state.config.challenge_penalty_blocks
            )

        return None

    def _process_challenge(self, declarant: Player) -> VictoryType | None:
        """Process a challenge to a declaration.

        Args:
            declarant: The player who declared.

        Returns:
            VictoryType if challenge succeeds, None otherwise.
        """
        if not self.state.challenger:
            return None

        challenger = self.state.get_player(self.state.challenger)
        if not challenger:
            return None

        is_valid, _ = validate_declaration(
            declarant,
            self.state.config.victory_threshold,
        )

        if is_valid:
            challenger.announced_hpv = True
            self.state.is_terminal = True
            self.state.victory_type = VictoryType.STANDARD
            self.state.winners = [declarant.id]
            return VictoryType.STANDARD
        else:
            self.state.is_terminal = True
            self.state.victory_type = VictoryType.CHALLENGE
            self.state.winners = [challenger.id]
            return VictoryType.CHALLENGE

    def handle_declaration(self, player_id: UUID) -> tuple[bool, str | None]:
        """Handle a player's declaration of victory.

        Args:
            player_id: ID of player declaring.

        Returns:
            Tuple of (success, error_message).
        """
        if self.state.phase != Phase.DECLARATION:
            return False, "Not in declaration phase"

        player = self.state.get_player(player_id)
        if not player:
            return False, "Invalid player ID"

        self.state.current_declarant = player_id
        self.state.phase = Phase.CHALLENGE_PENDING
        return True, None

    def handle_challenge(self, challenger_id: UUID) -> tuple[bool, str | None]:
        """Handle a challenge to a declaration.

        Args:
            challenger_id: ID of player challenging.

        Returns:
            Tuple of (success, error_message).
        """
        if self.state.phase != Phase.CHALLENGE_PENDING:
            return False, "No declaration to challenge"

        challenger = self.state.get_player(challenger_id)
        if not challenger:
            return False, "Invalid player ID"

        if challenger.id == self.state.current_declarant:
            return False, "Cannot challenge own declaration"

        self.state.challenger = challenger_id
        return True, None

    def advance_to_next_round(self) -> None:
        """Advance to the next round after no victory.

        Resets state for a new round.
        """
        self.state.round += 1
        self.state.phase = Phase.MARKET
        self.state.current_event = None
        self.state.pending_offers.clear()
        self.state.accepted_offers.clear()
        self.state.negotiation_sub_round = 0
        self.state.current_declarant = None
        self.state.challenger = None

    def get_available_events(self) -> list[MarketEvent]:
        """Get events that can be played this round.

        Returns:
            List of available market events.
        """
        return get_available_events(
            self.all_events,
            self.state.god.events_played,
            allow_repeats=True,
        )
