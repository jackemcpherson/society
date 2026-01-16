"""Replay command for viewing past Society games.

This module implements functionality for replaying and analyzing
previously played games from the database.
"""

import time
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="replay",
    help="Replay and analyze past games.",
    invoke_without_command=True,
)

console = Console()


@app.callback(invoke_without_command=True)
def replay(
    ctx: typer.Context,
    game_id: str = typer.Argument(None, help="Game ID to replay"),
    speed: float = typer.Option(1.0, "--speed", "-s", help="Playback speed multiplier"),
    step: bool = typer.Option(False, "--step", help="Step through actions manually"),
) -> None:
    """Replay a previously played game."""
    if ctx.invoked_subcommand is not None:
        return

    if game_id is None:
        console.print("[yellow]Usage: society replay <game_id>[/yellow]")
        console.print("[dim]Use 'society history' to list available games.[/dim]")
        raise typer.Exit(0)

    from society.persistence.repository import GameRepository

    db_path = Path("data/games.db")
    if not db_path.exists():
        console.print("[red]No games found. Play a game first![/red]")
        raise typer.Exit(1)

    repo = GameRepository(db_path)

    games = repo.list_games(limit=100)
    matching = [g for g in games if g["id"].startswith(game_id)]

    if not matching:
        console.print(f"[red]Game not found: {game_id}[/red]")
        raise typer.Exit(1)

    if len(matching) > 1:
        console.print(f"[yellow]Multiple games match '{game_id}'. Be more specific:[/yellow]")
        for g in matching:
            console.print(f"  {g['id'][:12]}... ({g['created_at'][:10]})")
        raise typer.Exit(1)

    full_game_id = matching[0]["id"]
    game_data = repo.get_game(full_game_id)
    actions = repo.get_actions(full_game_id)

    if not game_data:
        console.print(f"[red]Could not load game: {game_id}[/red]")
        raise typer.Exit(1)

    _display_game_header(game_data)

    if not actions:
        console.print("[yellow]No actions recorded for this game.[/yellow]")
        raise typer.Exit(0)

    _replay_actions(actions, speed, step)

    if game_data.get("victory_type"):
        console.print(f"\n[bold bright_green]Victory: {game_data['victory_type']}[/bold bright_green]")


def _display_game_header(game_data: dict) -> None:
    """Display game header information.

    Args:
        game_data: Game metadata dictionary.
    """
    console.rule("[bold bright_white]Game Replay[/bold bright_white]")

    console.print(f"[dim]Game ID: {game_data['id']}[/dim]")
    console.print(f"[dim]Created: {game_data['created_at']}[/dim]")
    console.print(f"[dim]Players: {game_data['player_count']}[/dim]")
    console.print(f"[dim]God Mode: {game_data['god_mode']}[/dim]")

    if game_data.get("rounds_played"):
        console.print(f"[dim]Rounds: {game_data['rounds_played']}[/dim]")

    console.print()


def _replay_actions(actions: list[dict], speed: float, step: bool) -> None:
    """Replay game actions.

    Args:
        actions: List of action dictionaries.
        speed: Playback speed multiplier.
        step: Whether to step through manually.
    """
    current_round = 0
    current_phase = ""

    for action in actions:
        action_round = action.get("round", 0)
        action_phase = action.get("phase", "")

        if action_round != current_round:
            current_round = action_round
            console.rule(f"[bold]Round {current_round}[/bold]")

        if action_phase != current_phase:
            current_phase = action_phase
            phase_display = current_phase.replace("_", " ").upper()
            console.print(f"\n[bright_cyan]>>> {phase_display}[/bright_cyan]")

        _display_action(action)

        if step:
            input()
        else:
            delay = 0.5 / speed
            time.sleep(delay)


def _display_action(action: dict) -> None:
    """Display a single action.

    Args:
        action: Action dictionary.
    """
    actor = action.get("actor_name", "System")
    action_type = action.get("action_type", "unknown").replace("_", " ").title()
    success = action.get("success", True)

    style = "bright_white" if success else "bright_red"

    console.print(f"  [{style}]{actor}[/{style}]: {action_type}")

    if not success and action.get("error_message"):
        console.print(f"    [dim red]{action['error_message']}[/dim red]")


@app.command()
def summary(
    game_id: str = typer.Argument(..., help="Game ID to summarize"),
) -> None:
    """Display a summary of a completed game."""
    import json

    from society.persistence.repository import GameRepository

    db_path = Path("data/games.db")
    if not db_path.exists():
        console.print("[red]No games found.[/red]")
        raise typer.Exit(1)

    repo = GameRepository(db_path)

    games = repo.list_games(limit=100)
    matching = [g for g in games if g["id"].startswith(game_id)]

    if not matching:
        console.print(f"[red]Game not found: {game_id}[/red]")
        raise typer.Exit(1)

    if len(matching) > 1:
        console.print("[yellow]Multiple games match. Be more specific.[/yellow]")
        raise typer.Exit(1)

    full_game_id = matching[0]["id"]
    game_data = repo.get_game(full_game_id)
    stats = repo.get_game_stats(full_game_id)

    if not game_data:
        console.print("[red]Could not load game.[/red]")
        raise typer.Exit(1)

    console.rule("[bold]Game Summary[/bold]")

    table = Table(show_header=False, border_style="dim")
    table.add_column("Field", style="dim")
    table.add_column("Value", style="bright_white")

    table.add_row("Game ID", game_data["id"][:12] + "...")
    table.add_row("Created", game_data["created_at"][:19])
    table.add_row("Completed", game_data.get("completed_at", "In Progress")[:19] if game_data.get("completed_at") else "In Progress")
    table.add_row("Players", str(game_data["player_count"]))
    table.add_row("God Mode", game_data["god_mode"])
    table.add_row("Rounds Played", str(game_data.get("rounds_played", 0)))
    table.add_row("Victory Type", game_data.get("victory_type") or "N/A")

    if game_data.get("winners"):
        winners = json.loads(game_data["winners"]) if isinstance(game_data["winners"], str) else game_data["winners"]
        table.add_row("Winners", str(len(winners)) + " player(s)")

    console.print(table)

    if stats:
        console.print("\n[bold]Statistics:[/bold]")
        stats_table = Table(show_header=False, border_style="dim")
        stats_table.add_column("Stat", style="dim")
        stats_table.add_column("Value", style="bright_cyan")

        stats_table.add_row("Total Actions", str(stats["total_actions"]))
        stats_table.add_row("Unique Rounds", str(stats["unique_rounds"]))
        stats_table.add_row("Failed Actions", str(stats["failed_actions"]))

        console.print(stats_table)


@app.command()
def actions(
    game_id: str = typer.Argument(..., help="Game ID"),
    limit: int = typer.Option(50, "--limit", "-l", help="Maximum actions to show"),
    offset: int = typer.Option(0, "--offset", help="Starting action number"),
    phase: str = typer.Option(None, "--phase", "-p", help="Filter by phase"),
) -> None:
    """List actions from a game."""
    from society.persistence.repository import GameRepository

    db_path = Path("data/games.db")
    if not db_path.exists():
        console.print("[red]No games found.[/red]")
        raise typer.Exit(1)

    repo = GameRepository(db_path)

    games = repo.list_games(limit=100)
    matching = [g for g in games if g["id"].startswith(game_id)]

    if not matching:
        console.print(f"[red]Game not found: {game_id}[/red]")
        raise typer.Exit(1)

    if len(matching) > 1:
        console.print("[yellow]Multiple games match. Be more specific.[/yellow]")
        raise typer.Exit(1)

    full_game_id = matching[0]["id"]
    all_actions = repo.get_actions(full_game_id, from_sequence=offset, limit=limit)

    if phase:
        all_actions = [a for a in all_actions if a.get("phase", "").lower() == phase.lower()]

    if not all_actions:
        console.print("[yellow]No actions found.[/yellow]")
        raise typer.Exit(0)

    table = Table(title=f"Actions (showing {len(all_actions)})", border_style="bright_blue")
    table.add_column("#", style="dim", width=4)
    table.add_column("Round", style="white", width=5)
    table.add_column("Phase", style="cyan", width=12)
    table.add_column("Actor", style="bright_white", width=12)
    table.add_column("Action", style="bright_yellow")
    table.add_column("OK", style="bright_green", width=3)

    for action in all_actions:
        seq = str(action.get("sequence", 0))
        rnd = str(action.get("round", 0))
        phs = action.get("phase", "").replace("_", " ").title()[:12]
        actor = action.get("actor_name", "")[:12]
        act = action.get("action_type", "").replace("_", " ").title()
        ok = "[green]Y[/green]" if action.get("success") else "[red]N[/red]"

        table.add_row(seq, rnd, phs, actor, act, ok)

    console.print(table)
