"""Demo script to showcase the Society game UI.

This script demonstrates the Rich-based terminal UI by setting up
a game and displaying various UI components and layouts.
"""

import asyncio

from society.core.engine import GameEngine
from society.core.models import AgentType, Phase
from society.core.state import GameConfig, PlayerConfig
from society.god.random_god import RandomGodAgent
from society.ui import GameRenderer


async def main() -> None:
    """Run the UI demo."""
    config = GameConfig(
        victory_threshold=30,
        god_reserve=15,
        negotiation_rounds=3,
        random_seed=42,
    )

    engine = GameEngine(config, god_mode="random")

    players = [
        PlayerConfig(name="Alice", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Bob", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Carol", agent_type=AgentType.RANDOM),
        PlayerConfig(name="Dave", agent_type=AgentType.RANDOM),
    ]

    engine.initialize_game(players)

    renderer = GameRenderer()

    renderer.render_welcome()
    input()

    renderer.clear()
    renderer.render_setup(engine.state)
    input()

    god_agent = RandomGodAgent({"seed": 42})

    for round_num in range(1, 4):
        renderer.clear()
        renderer.rule(f"Round {round_num}", style="bright_magenta")

        if engine.state.phase == Phase.MARKET:
            available_events = engine.get_available_events()
            event = await god_agent.select_event(None, available_events)
            engine.apply_event(event)

            renderer.render_phase_transition(Phase.SETUP, Phase.MARKET, round_num)
            renderer.render_god_view(engine.state)
            input()

        if engine.state.phase == Phase.NEGOTIATION:
            renderer.clear()
            renderer.render_phase_transition(Phase.MARKET, Phase.NEGOTIATION, round_num)
            renderer.render_god_view(engine.state)
            input()

            engine.advance_negotiation()

        if engine.state.phase == Phase.RESOLUTION:
            renderer.clear()
            renderer.render_phase_transition(
                Phase.NEGOTIATION, Phase.RESOLUTION, round_num
            )
            engine.execute_trades()
            renderer.render_god_view(engine.state)
            input()

            engine.state.phase = Phase.DECLARATION

        if engine.state.phase == Phase.DECLARATION:
            renderer.clear()
            renderer.render_phase_transition(
                Phase.RESOLUTION, Phase.DECLARATION, round_num
            )
            renderer.render_god_view(engine.state)
            input()

            engine.state.round += 1
            engine.state.phase = Phase.MARKET

    renderer.clear()
    renderer.render_message(
        "UI Demo Complete!\n\n"
        "This demonstrates:\n"
        "• Welcome screen\n"
        "• Setup view\n"
        "• Phase transitions\n"
        "• God's view with full game state\n"
        "• Market events\n"
        "• Trade summaries\n"
        "• Action history\n\n"
        "Phase 4 (UI) is complete!",
        title="Demo Summary",
        style="success",
    )


if __name__ == "__main__":
    asyncio.run(main())
