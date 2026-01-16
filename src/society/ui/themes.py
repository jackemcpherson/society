"""UI themes and color schemes for the Society game.

This module defines consistent color palettes, styles, and visual constants
used throughout the terminal UI rendering.
"""

from rich.style import Style
from rich.theme import Theme

ROLE_COLORS = {
    "citizen": "bright_blue",
    "hpv_carrier": "bright_red",
    "communist": "bright_yellow",
}

INDUSTRY_COLORS = {
    "lumber": "color(94)",
    "electricity": "bright_yellow",
    "sewage": "color(94)",
    "politics": "bright_magenta",
    "cryptocurrency": "cyan",
    "agriculture": "green",
    "pharmaceuticals": "bright_cyan",
    "entertainment": "magenta",
}

PHASE_COLORS = {
    "setup": "dim white",
    "market": "bright_yellow",
    "negotiation": "bright_blue",
    "resolution": "bright_green",
    "declaration": "bright_red",
    "challenge_pending": "bright_magenta",
    "terminal": "dim white",
}

UI_STYLES = {
    "title": Style(color="bright_white", bold=True, underline=True),
    "subtitle": Style(color="white", bold=True),
    "header": Style(color="cyan", bold=True),
    "info": Style(color="bright_white"),
    "dim": Style(color="white", dim=True),
    "success": Style(color="bright_green", bold=True),
    "warning": Style(color="bright_yellow", bold=True),
    "error": Style(color="bright_red", bold=True),
    "god": Style(color="bright_magenta", bold=True),
    "wealth": Style(color="bright_yellow"),
    "blocks": Style(color="yellow"),
    "infected": Style(color="bright_red", bold=True),
    "healthy": Style(color="bright_green"),
    "trade_positive": Style(color="bright_green"),
    "trade_negative": Style(color="bright_red"),
    "event": Style(color="bright_cyan", italic=True),
}

SOCIETY_THEME = Theme(
    {
        "title": "bold underline bright_white",
        "subtitle": "bold white",
        "header": "bold cyan",
        "info": "bright_white",
        "dim": "dim white",
        "success": "bold bright_green",
        "warning": "bold bright_yellow",
        "error": "bold bright_red",
        "god": "bold bright_magenta",
        "wealth": "bright_yellow",
        "blocks": "yellow",
        "infected": "bold bright_red",
        "healthy": "bright_green",
        "trade.positive": "bright_green",
        "trade.negative": "bright_red",
        "event": "italic bright_cyan",
        "phase.setup": "dim white",
        "phase.market": "bright_yellow",
        "phase.negotiation": "bright_blue",
        "phase.resolution": "bright_green",
        "phase.declaration": "bright_red",
        "phase.challenge_pending": "bright_magenta",
        "phase.terminal": "dim white",
        "role.citizen": "bright_blue",
        "role.hpv_carrier": "bright_red",
        "role.communist": "bright_yellow",
        "industry.lumber": "color(94)",
        "industry.electricity": "bright_yellow",
        "industry.sewage": "color(94)",
        "industry.politics": "bright_magenta",
        "industry.cryptocurrency": "cyan",
        "industry.agriculture": "green",
        "industry.pharmaceuticals": "bright_cyan",
        "industry.entertainment": "magenta",
    }
)

SYMBOLS = {
    "block": "▪",
    "arrow_right": "→",
    "arrow_left": "←",
    "arrow_up": "↑",
    "arrow_down": "↓",
    "check": "✓",
    "cross": "✗",
    "infected": "[!]",
    "healthy": "[+]",
    "god": "[G]",
    "trade": "⇄",
    "give": "➤",
    "receive": "⬅",
    "declare": "[V]",
    "challenge": "[X]",
}

BOX_CHARS = {
    "horizontal": "─",
    "vertical": "│",
    "top_left": "┌",
    "top_right": "┐",
    "bottom_left": "└",
    "bottom_right": "┘",
    "t_down": "┬",
    "t_up": "┴",
    "t_right": "├",
    "t_left": "┤",
    "cross": "┼",
}


def get_role_color(role: str) -> str:
    """Get the color for a specific role.

    Args:
        role: Role name as a string.

    Returns:
        Rich color string for the role.
    """
    return ROLE_COLORS.get(role.lower(), "white")


def get_industry_color(industry: str) -> str:
    """Get the color for a specific industry.

    Args:
        industry: Industry name as a string.

    Returns:
        Rich color string for the industry.
    """
    return INDUSTRY_COLORS.get(industry.lower(), "white")


def get_phase_color(phase: str) -> str:
    """Get the color for a specific game phase.

    Args:
        phase: Phase name as a string.

    Returns:
        Rich color string for the phase.
    """
    return PHASE_COLORS.get(phase.lower(), "white")


def format_blocks(count: int) -> str:
    """Format a block count with the block symbol.

    Args:
        count: Number of blocks.

    Returns:
        Formatted string with block symbol.
    """
    return f"{count} {SYMBOLS['block']}"
