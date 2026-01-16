"""Play command for starting a new Society game.

This module implements the main game loop and player interaction for
running a Society game through the CLI.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

import typer
from rich.console import Console

from society.core.engine import GameEngine
from society.core.models import ActionType, AgentType, Phase
from society.core.state import (
    ActionContext,
    GameAction,
    GameConfig,
    GodObservation,
    Player,
    PlayerConfig,
    PlayerObservation,
)

if TYPE_CHECKING:
    from society.agents.base import BaseAgent
    from society.core.state import MarketEvent
    from society.god.base import BaseGodAgent
    from society.persistence.repository import GameRepository
    from society.ui.renderer import GameRenderer

app = typer.Typer(
    name="play",
    help="Start a new Society game.",
    invoke_without_command=True,
)

console = Console()


@app.callback(invoke_without_command=True)
def play(
    ctx: typer.Context,
    players: int = typer.Option(4, "--players", "-p", help="Number of players (3-8)"),
    human: str = typer.Option(None, "--human", "-h", help="Name for human player"),
    god: str = typer.Option("random", "--god", "-g", help="God mode: human, random, llm"),
    seed: int = typer.Option(None, "--seed", "-s", help="Random seed for reproducibility"),
    victory: int = typer.Option(30, "--victory", "-v", help="Victory threshold (blocks)"),
    verbose: bool = typer.Option(False, "--verbose", help="Enable verbose output"),
) -> None:
    """Start a new Society game."""
    if ctx.invoked_subcommand is not None:
        return

    from society.cli.prompts import (
        display_victory,
    )
    from society.ui.renderer import GameRenderer

    renderer = GameRenderer(console)
    renderer.render_welcome()
    input()

    config = GameConfig(
        victory_threshold=victory,
        random_seed=seed,
    )

    engine = GameEngine(config, god_mode=god)

    player_configs = _create_player_configs(players, human)

    engine.initialize_game(player_configs)

    _ensure_data_dir()
    from society.persistence.repository import GameRepository
    repo = GameRepository(Path("data/games.db"))
    game_id = repo.create_game(engine.state)

    agents = _create_agents(engine.state.players, player_configs)
    god_agent = _create_god_agent(god, seed)

    action_sequence = 0

    try:
        asyncio.run(_game_loop(
            engine,
            agents,
            god_agent,
            renderer,
            repo,
            game_id,
            action_sequence,
            verbose,
        ))
    except KeyboardInterrupt:
        console.print("\n[yellow]Game interrupted.[/yellow]")
    finally:
        repo.complete_game(game_id, engine.state)

    if engine.state.is_terminal:
        winner_names = [p.name for p in engine.state.players if p.id in engine.state.winners]
        winner_names.append("God")
        display_victory(
            engine.state.victory_type.value if engine.state.victory_type else "unknown",
            winner_names,
        )

        renderer.render_terminal(
            engine.state,
            engine.state.victory_type.value if engine.state.victory_type else "unknown",
            winner_names,
        )


async def _game_loop(
    engine: GameEngine,
    agents: dict[UUID, BaseAgent],
    god_agent: BaseGodAgent,
    renderer: GameRenderer,
    repo: GameRepository,
    game_id: str,
    action_sequence: int,
    verbose: bool,
) -> None:
    """Run the main game loop.

    Args:
        engine: Game engine instance.
        agents: Mapping of player IDs to agents.
        god_agent: God agent instance.
        renderer: UI renderer.
        repo: Game repository for persistence.
        game_id: ID of current game.
        action_sequence: Starting action sequence number.
        verbose: Enable verbose output.
    """
    from society.cli.prompts import (
        display_event,
        display_phase_change,
        display_round_start,
    )

    while not engine.state.is_terminal and engine.state.round <= engine.state.config.max_rounds:
        display_round_start(engine.state.round, engine.state.phase)

        if engine.state.phase == Phase.MARKET:
            display_phase_change(Phase.MARKET)
            event = await _handle_market_phase(engine, god_agent, renderer)
            display_event(event)

            action = GameAction(
                round=engine.state.round,
                phase=Phase.MARKET,
                actor_id=None,
                actor_name="God",
                action_type=ActionType.SELECT_EVENT,
                payload={"event_id": event.id},
            )
            engine.state.action_history.append(action)
            repo.log_action(game_id, action, action_sequence)
            action_sequence += 1

        if engine.state.phase == Phase.NEGOTIATION:
            display_phase_change(Phase.NEGOTIATION)
            action_sequence = await _handle_negotiation_phase(
                engine, agents, renderer, repo, game_id, action_sequence, verbose
            )

        if engine.state.phase == Phase.RESOLUTION:
            display_phase_change(Phase.RESOLUTION)
            engine.execute_trades()

            victory = engine.check_victory()
            if victory:
                break

            engine.state.phase = Phase.DECLARATION

        if engine.state.phase == Phase.DECLARATION:
            display_phase_change(Phase.DECLARATION)
            declared = await _handle_declaration_phase(
                engine, agents, renderer, repo, game_id, action_sequence, verbose
            )

            if engine.state.phase == Phase.CHALLENGE_PENDING:
                display_phase_change(Phase.CHALLENGE_PENDING)
                await _handle_challenge_phase(
                    engine, agents, renderer, repo, game_id, action_sequence, verbose
                )

            victory = engine.check_victory()
            if victory:
                break

            if not declared or engine.state.phase == Phase.DECLARATION:
                engine.advance_to_next_round()

        if verbose:
            renderer.render_god_view(engine.state)


async def _handle_market_phase(
    engine: GameEngine,
    god_agent: BaseGodAgent,
    renderer: GameRenderer,
) -> MarketEvent:
    """Handle the market phase.

    Args:
        engine: Game engine.
        god_agent: God agent instance.
        renderer: UI renderer.

    Returns:
        Selected market event.
    """
    available_events = engine.get_available_events()

    observation = GodObservation(
        round=engine.state.round,
        phase=engine.state.phase,
        all_players=engine.state.players,
        house_reserve=engine.state.god.house_reserve,
        available_events=available_events,
        infection_status={p.name: p.infected for p in engine.state.players},
        role_assignments={p.name: p.role for p in engine.state.players},
        action_history=engine.state.action_history,
    )

    event = await god_agent.select_event(observation, available_events)
    engine.apply_event(event)

    return event


async def _handle_negotiation_phase(
    engine: GameEngine,
    agents: dict[UUID, BaseAgent],
    renderer: GameRenderer,
    repo: GameRepository,
    game_id: str,
    action_sequence: int,
    verbose: bool,
) -> int:
    """Handle the negotiation phase.

    Args:
        engine: Game engine.
        agents: Player agents.
        renderer: UI renderer.
        repo: Game repository.
        game_id: Current game ID.
        action_sequence: Current action sequence.
        verbose: Enable verbose output.

    Returns:
        Updated action sequence.
    """
    for sub_round in range(engine.state.config.negotiation_rounds):
        console.print(f"\n[dim]--- Negotiation Sub-round {sub_round + 1} ---[/dim]")

        for player in engine.state.players:
            agent = agents[player.id]
            observation = _create_player_observation(engine, player)
            valid_actions = _get_valid_actions(engine, player)
            context = _create_action_context(engine, player)

            action = await agent.choose_action(observation, valid_actions, context)

            success, result = _process_player_action(engine, player, action)

            if verbose or action.action_type != ActionType.PASS:
                action_name = action.action_type.value.replace("_", " ").title()
                console.print(f"  {player.name}: {action_name}")

            action.success = success
            if not success:
                action.error_message = result

            engine.state.action_history.append(action)
            repo.log_action(game_id, action, action_sequence)
            action_sequence += 1

            for offer in list(engine.state.pending_offers):
                if offer.recipient_id == player.id:
                    continue

                recipient = engine.state.get_player(offer.recipient_id)
                if not recipient:
                    continue

                recipient_agent = agents[recipient.id]
                recipient_obs = _create_player_observation(engine, recipient)

                response = await recipient_agent.respond_to_offer(recipient_obs, offer)

                response_success, _ = engine.respond_to_offer(offer.id, response)

                if response == "accept":
                    console.print(f"    {recipient.name} accepted offer from {player.name}")

        engine.advance_negotiation()
        if engine.state.phase != Phase.NEGOTIATION:
            break

    return action_sequence


async def _handle_declaration_phase(
    engine: GameEngine,
    agents: dict[UUID, BaseAgent],
    renderer: GameRenderer,
    repo: GameRepository,
    game_id: str,
    action_sequence: int,
    verbose: bool,
) -> bool:
    """Handle the declaration phase.

    Args:
        engine: Game engine.
        agents: Player agents.
        renderer: UI renderer.
        repo: Game repository.
        game_id: Current game ID.
        action_sequence: Current action sequence.
        verbose: Enable verbose output.

    Returns:
        True if someone declared.
    """
    for player in engine.state.players:
        agent = agents[player.id]
        observation = _create_player_observation(engine, player)
        valid_actions = [ActionType.DECLARE, ActionType.PASS]
        context = _create_action_context(engine, player)

        action = await agent.choose_action(observation, valid_actions, context)

        if action.action_type == ActionType.DECLARE:
            console.print(f"\n[bold bright_red]{player.name} declares victory![/bold bright_red]")
            success, error = engine.handle_declaration(player.id)

            action.success = success
            action.error_message = error
            engine.state.action_history.append(action)
            repo.log_action(game_id, action, action_sequence)

            return True

    return False


async def _handle_challenge_phase(
    engine: GameEngine,
    agents: dict[UUID, BaseAgent],
    renderer: GameRenderer,
    repo: GameRepository,
    game_id: str,
    action_sequence: int,
    verbose: bool,
) -> None:
    """Handle the challenge phase.

    Args:
        engine: Game engine.
        agents: Player agents.
        renderer: UI renderer.
        repo: Game repository.
        game_id: Current game ID.
        action_sequence: Current action sequence.
        verbose: Enable verbose output.
    """
    declarant = engine.state.get_player(engine.state.current_declarant)
    if not declarant:
        return

    for player in engine.state.players:
        if player.id == engine.state.current_declarant:
            continue

        agent = agents[player.id]
        observation = _create_player_observation(engine, player)
        valid_actions = [ActionType.CHALLENGE, ActionType.PASS]
        context = _create_action_context(engine, player)
        context.current_declarant = declarant.name

        action = await agent.choose_action(observation, valid_actions, context)

        if action.action_type == ActionType.CHALLENGE:
            console.print(f"\n[bold bright_magenta]{player.name} challenges {declarant.name}![/bold bright_magenta]")
            success, error = engine.handle_challenge(player.id)

            action.success = success
            action.error_message = error
            engine.state.action_history.append(action)
            repo.log_action(game_id, action, action_sequence)

            return


def _create_player_configs(player_count: int, human_name: str | None) -> list[PlayerConfig]:
    """Create player configurations.

    Args:
        player_count: Number of players.
        human_name: Name for human player, if any.

    Returns:
        List of player configurations.
    """
    ai_names = ["Alice", "Bob", "Carol", "Dave", "Eve", "Frank", "Grace", "Hank"]
    configs = []

    if human_name:
        configs.append(PlayerConfig(
            name=human_name,
            agent_type=AgentType.HUMAN,
        ))
        ai_names = [n for n in ai_names if n.lower() != human_name.lower()]

    remaining = player_count - len(configs)
    for i in range(remaining):
        configs.append(PlayerConfig(
            name=ai_names[i],
            agent_type=AgentType.RANDOM,
        ))

    return configs


def _create_agents(players: list[Player], configs: list[PlayerConfig]) -> dict[UUID, BaseAgent]:
    """Create agent instances for all players.

    Args:
        players: List of Player objects.
        configs: Player configurations.

    Returns:
        Mapping of player IDs to agent instances.
    """
    from society.agents.human import HumanAgent
    from society.agents.random_agent import RandomAgent

    agents = {}
    config_map = {c.name: c for c in configs}

    for player in players:
        config = config_map.get(player.name)
        agent_config = config.agent_config if config else {}

        if player.agent_type == AgentType.HUMAN:
            agents[player.id] = HumanAgent(player.id, player.name, agent_config)
        elif player.agent_type == AgentType.RANDOM:
            agents[player.id] = RandomAgent(player.id, player.name, agent_config)
        else:
            agents[player.id] = RandomAgent(player.id, player.name, agent_config)

    return agents


def _create_god_agent(mode: str, seed: int | None) -> BaseGodAgent:
    """Create a God agent based on mode.

    Args:
        mode: God mode string.
        seed: Random seed, if any.

    Returns:
        God agent instance.
    """
    from society.god.human_god import HumanGodAgent
    from society.god.random_god import RandomGodAgent

    config = {"seed": seed} if seed else {}

    if mode == "human":
        return HumanGodAgent(config)
    elif mode == "llm":
        from society.god.llm_god import GeminiGodAgent
        return GeminiGodAgent(config)
    else:
        return RandomGodAgent(config)


def _create_player_observation(engine: GameEngine, player: Player) -> PlayerObservation:
    """Create a player observation from game state.

    Args:
        engine: Game engine.
        player: Player to create observation for.

    Returns:
        PlayerObservation for the player.
    """
    incoming = [o for o in engine.state.pending_offers if o.recipient_id == player.id]
    outgoing = [o for o in engine.state.pending_offers if o.proposer_id == player.id]

    all_wealth = {}
    if engine.state.config.public_wealth:
        all_wealth = {p.name: p.wealth for p in engine.state.players}

    return PlayerObservation(
        round=engine.state.round,
        phase=engine.state.phase,
        current_event_description=(
            engine.state.current_event.description if engine.state.current_event else None
        ),
        target_industry=(
            engine.state.current_event.target_industry if engine.state.current_event else None
        ),
        all_industries={p.name: p.industry for p in engine.state.players},
        announced_hpv={p.name: p.announced_hpv for p in engine.state.players},
        own_wealth=player.wealth,
        own_role=player.role,
        own_infected=player.infected,
        all_wealth=all_wealth,
        incoming_offers=incoming,
        outgoing_offers=outgoing,
        public_trade_history=[],
        declaration_history=[],
    )


def _create_action_context(engine: GameEngine, player: Player) -> ActionContext:
    """Create action context for a player.

    Args:
        engine: Game engine.
        player: Player to create context for.

    Returns:
        ActionContext for decision making.
    """
    available_partners = [
        p.name for p in engine.state.players if p.id != player.id
    ]

    current_declarant = None
    if engine.state.current_declarant:
        declarant = engine.state.get_player(engine.state.current_declarant)
        if declarant:
            current_declarant = declarant.name

    return ActionContext(
        config=engine.state.config,
        current_declarant=current_declarant,
        available_partners=available_partners,
    )


def _get_valid_actions(engine: GameEngine, player: Player) -> list[ActionType]:
    """Get valid actions for a player in current state.

    Args:
        engine: Game engine.
        player: Player to get actions for.

    Returns:
        List of valid action types.
    """
    phase = engine.state.phase
    actions = []

    if phase == Phase.NEGOTIATION:
        actions = [ActionType.PROPOSE_OFFER, ActionType.PASS]

        incoming = [o for o in engine.state.pending_offers if o.recipient_id == player.id]
        if incoming:
            actions.extend([ActionType.ACCEPT_OFFER, ActionType.REJECT_OFFER])

    elif phase == Phase.DECLARATION:
        actions = [ActionType.DECLARE, ActionType.PASS]

    elif phase == Phase.CHALLENGE_PENDING:
        if player.id != engine.state.current_declarant:
            actions = [ActionType.CHALLENGE, ActionType.PASS]

    return actions


def _process_player_action(
    engine: GameEngine,
    player: Player,
    action: GameAction,
) -> tuple[bool, str | None]:
    """Process a player action.

    Args:
        engine: Game engine.
        player: Player taking action.
        action: Action to process.

    Returns:
        Tuple of (success, error_message).
    """
    if action.action_type == ActionType.PASS:
        return True, None

    elif action.action_type == ActionType.PROPOSE_OFFER:
        recipient_name = action.payload.get("recipient_name")
        recipient = engine.state.get_player_by_name(recipient_name)
        if not recipient:
            return False, f"Player not found: {recipient_name}"

        success, error, _ = engine.propose_trade(
            player.id,
            recipient.id,
            action.payload.get("give", 0),
            action.payload.get("receive", 0),
        )
        return success, error

    elif action.action_type == ActionType.DECLARE:
        return engine.handle_declaration(player.id)

    elif action.action_type == ActionType.CHALLENGE:
        return engine.handle_challenge(player.id)

    return True, None


def _ensure_data_dir() -> None:
    """Ensure the data directory exists."""
    Path("data").mkdir(exist_ok=True)
