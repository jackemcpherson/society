"""UI rendering components for the Society game.

This package provides Rich-based terminal UI components for rendering
game state, including themes, layouts, components, and the main renderer.
"""

from society.ui.components import (
    create_action_log_table,
    create_game_status_panel,
    create_info_box,
    create_market_event_panel,
    create_phase_banner,
    create_player_info_panel,
    create_title_panel,
    create_trade_offer_table,
    create_victory_panel,
    create_wealth_table,
)
from society.ui.layouts import (
    create_god_view_layout,
    create_main_layout,
    create_negotiation_view_layout,
    create_player_grid_layout,
    create_player_view_layout,
    create_setup_view_layout,
    create_terminal_view_layout,
)
from society.ui.renderer import GameRenderer
from society.ui.themes import (
    SOCIETY_THEME,
    SYMBOLS,
    UI_STYLES,
    format_blocks,
    get_industry_color,
    get_phase_color,
    get_role_color,
)

__all__ = [
    "SOCIETY_THEME",
    "SYMBOLS",
    "UI_STYLES",
    "GameRenderer",
    "create_action_log_table",
    "create_game_status_panel",
    "create_god_view_layout",
    "create_info_box",
    "create_main_layout",
    "create_market_event_panel",
    "create_negotiation_view_layout",
    "create_phase_banner",
    "create_player_grid_layout",
    "create_player_info_panel",
    "create_player_view_layout",
    "create_setup_view_layout",
    "create_terminal_view_layout",
    "create_title_panel",
    "create_trade_offer_table",
    "create_victory_panel",
    "create_wealth_table",
    "format_blocks",
    "get_industry_color",
    "get_phase_color",
    "get_role_color",
]
