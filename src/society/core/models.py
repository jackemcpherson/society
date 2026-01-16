"""Core enumeration types for the Society game.

This module defines all enumerated types used throughout the game,
corresponding to definitions in RULES.md.
"""

from enum import Enum


class Phase(str, Enum):
    """Game phases as defined in [RULES §4.2].

    The game progresses through these phases in sequence each round.
    """

    SETUP = "setup"
    MARKET = "market"
    NEGOTIATION = "negotiation"
    RESOLUTION = "resolution"
    DECLARATION = "declaration"
    CHALLENGE_PENDING = "challenge_pending"
    TERMINAL = "terminal"


class Role(str, Enum):
    """Player roles as defined in [RULES §3.3].

    Roles are private information known only to the player and God.
    """

    CITIZEN = "citizen"
    HPV_CARRIER = "hpv_carrier"
    COMMUNIST = "communist"


class Industry(str, Enum):
    """Industries as defined in [RULES §3.2].

    Each player is assigned one industry which determines their
    interaction with market events.
    """

    LUMBER = "lumber"
    ELECTRICITY = "electricity"
    SEWAGE = "sewage"
    POLITICS = "politics"
    CRYPTOCURRENCY = "cryptocurrency"
    AGRICULTURE = "agriculture"
    PHARMACEUTICALS = "pharmaceuticals"
    ENTERTAINMENT = "entertainment"


class VictoryType(str, Enum):
    """Victory conditions as defined in [RULES §7].

    Multiple victory conditions may trigger simultaneously with
    priority: HPV > Standard > Challenge > Communist Upset.
    """

    STANDARD = "standard"
    CHALLENGE = "challenge"
    HPV = "hpv"
    COMMUNIST_UPSET = "communist_upset"


class ActionType(str, Enum):
    """Player action types as defined in [RULES §10.3].

    These are the possible actions players and God can take
    during different game phases.
    """

    PROPOSE_OFFER = "propose_offer"
    ACCEPT_OFFER = "accept_offer"
    REJECT_OFFER = "reject_offer"
    COUNTER_OFFER = "counter_offer"
    PASS = "pass"
    DECLARE = "declare"
    CHALLENGE = "challenge"
    SELECT_EVENT = "select_event"


class AgentType(str, Enum):
    """Agent implementation types.

    Determines how a player's decisions are made.
    """

    HUMAN = "human"
    RANDOM = "random"
    LLM_GEMINI = "llm_gemini"


class GodMode(str, Enum):
    """God player control modes.

    Determines how the God player's decisions are made.
    """

    HUMAN = "human"
    RANDOM = "random"
    LLM = "llm"
