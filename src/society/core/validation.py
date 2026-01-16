"""Validation utilities for game actions and state.

This module provides functions to validate trades, offers, and other
game actions according to the rules in RULES.md.
"""

from society.core.models import Industry
from society.core.state import GameState, Player, TradeOffer


def validate_trade_offer(
    offer: TradeOffer,
    proposer: Player,
    recipient: Player,
    config: "GameConfig",
) -> tuple[bool, str | None]:
    """Validate a trade offer against current player states.

    Args:
        offer: The trade offer to validate.
        proposer: The player proposing the trade.
        recipient: The player receiving the offer.
        config: Game configuration for rule checking.

    Returns:
        Tuple of (is_valid, error_message). If valid, error_message is None.
    """
    if offer.give > proposer.wealth:
        return (
            False,
            f"{proposer.name} cannot give {offer.give} blocks (only has {proposer.wealth})",
        )

    if offer.receive > recipient.wealth:
        return (
            False,
            f"{recipient.name} cannot give {offer.receive} blocks (only has {recipient.wealth})",
        )

    if offer.give == 0 and offer.receive == 0:
        return False, "Trade must involve at least one block"

    if offer.give == 0 or offer.receive == 0:
        if not config.allow_gifts:
            return False, "One-sided transfers (gifts) are not allowed"

    return True, None


def validate_declaration(
    player: Player,
    victory_threshold: int,
) -> tuple[bool, str | None]:
    """Validate that a player can declare victory.

    Args:
        player: The player attempting to declare.
        victory_threshold: Number of blocks required to win.

    Returns:
        Tuple of (is_valid, error_message). If valid, error_message is None.
    """
    if player.wealth >= victory_threshold:
        return True, None
    return (
        False,
        f"{player.name} has {player.wealth} blocks but needs {victory_threshold}",
    )


def check_block_conservation(state: GameState, total_blocks: int) -> bool:
    """Verify that total blocks in the game are conserved.

    Args:
        state: Current game state.
        total_blocks: Expected total number of blocks.

    Returns:
        True if blocks are conserved, False otherwise.
    """
    player_blocks = sum(p.wealth for p in state.players)
    god_blocks = state.god.house_reserve
    current_total = player_blocks + god_blocks

    return current_total == total_blocks


def get_total_blocks(state: GameState) -> int:
    """Calculate total blocks in the game.

    Args:
        state: Current game state.

    Returns:
        Total number of blocks across all players and God.
    """
    player_blocks = sum(p.wealth for p in state.players)
    god_blocks = state.god.house_reserve
    return player_blocks + god_blocks


def is_communist_winner(state: GameState) -> tuple[bool, Player | None]:
    """Check if the Communist has achieved their victory condition.

    The Communist wins if they have STRICTLY minimum wealth when
    the game ends (not tied) [RULES §8.2].

    Args:
        state: Current game state.

    Returns:
        Tuple of (is_winner, communist_player). If not applicable, returns (False, None).
    """
    from society.core.models import Role

    communist = next((p for p in state.players if p.role == Role.COMMUNIST), None)
    if not communist:
        return False, None

    if not state.players:
        return False, None

    min_wealth = min(p.wealth for p in state.players)
    players_with_min = [p for p in state.players if p.wealth == min_wealth]

    if len(players_with_min) == 1 and players_with_min[0].id == communist.id:
        return True, communist

    return False, None


def can_target_industry_trade(
    proposer: Player,
    recipient: Player,
    target_industry: Industry | None,
) -> bool:
    """Check if a trade is allowed under target industry enforcement.

    When enforce_target_trading is enabled, only the target industry
    player can be traded with [RULES §6.2.2].

    Args:
        proposer: Player proposing the trade.
        recipient: Player receiving the offer.
        target_industry: Current event's target industry, if any.

    Returns:
        True if trade is allowed, False otherwise.
    """
    if target_industry is None:
        return True

    return proposer.industry == target_industry or recipient.industry == target_industry
