"""Main Typer application for the Society game CLI.

This module defines the main CLI application and registers all commands.
"""

import typer
from rich.console import Console

from society.cli.commands import config, play, replay

app = typer.Typer(
    name="society",
    help="A game of economics, deception, and papillomaviruses.",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

console = Console()

app.add_typer(play.app, name="play")
app.add_typer(replay.app, name="replay")
app.add_typer(config.app, name="config")


@app.command()
def history(
    limit: int = typer.Option(10, "--limit", "-l", help="Number of games to show"),
    completed_only: bool = typer.Option(
        False, "--completed", "-c", help="Show only completed games"
    ),
) -> None:
    """List recent games from the database."""
    from pathlib import Path

    from rich.table import Table

    from society.persistence.repository import GameRepository

    db_path = Path("data/games.db")
    if not db_path.exists():
        console.print("[yellow]No games found. Play a game first![/yellow]")
        raise typer.Exit(0)

    repo = GameRepository(db_path)
    games = repo.list_games(completed_only=completed_only, limit=limit)

    if not games:
        console.print("[yellow]No games found.[/yellow]")
        raise typer.Exit(0)

    table = Table(title="Recent Games", border_style="bright_blue")
    table.add_column("Game ID", style="cyan", max_width=36)
    table.add_column("Created", style="white")
    table.add_column("Players", justify="right")
    table.add_column("Rounds", justify="right")
    table.add_column("Victory", style="bright_green")

    for game in games:
        game_id = game["id"][:8] + "..."
        created = game["created_at"][:19] if game["created_at"] else "N/A"
        players = str(game["player_count"])
        rounds = str(game["rounds_played"] or 0)
        victory = game["victory_type"] or "In Progress"

        table.add_row(game_id, created, players, rounds, victory)

    console.print(table)


@app.command()
def export(
    game_id: str = typer.Argument(..., help="Game ID to export"),
    output: str = typer.Option("game.json", "--output", "-o", help="Output file path"),
    fmt: str = typer.Option(
        "json", "--format", "-f", help="Export format (json or csv)"
    ),
) -> None:
    """Export a game's data to a file."""
    import json
    from pathlib import Path

    from society.persistence.repository import GameRepository

    db_path = Path("data/games.db")
    if not db_path.exists():
        console.print("[red]Database not found.[/red]")
        raise typer.Exit(1)

    repo = GameRepository(db_path)

    games = repo.list_games(limit=100)
    matching = [g for g in games if g["id"].startswith(game_id)]

    if not matching:
        console.print(f"[red]Game not found: {game_id}[/red]")
        raise typer.Exit(1)

    if len(matching) > 1:
        console.print(f"[yellow]Multiple games match '{game_id}'. Be more specific.[/yellow]")
        for g in matching:
            console.print(f"  {g['id']}")
        raise typer.Exit(1)

    full_game_id = matching[0]["id"]
    game_data = repo.get_game(full_game_id)
    actions = repo.get_actions(full_game_id)

    if fmt == "json":
        export_data = {
            "game": game_data,
            "actions": actions,
        }

        output_path = Path(output)
        with open(output_path, "w") as f:
            json.dump(export_data, f, indent=2, default=str)

        console.print(f"[green]Exported to {output_path}[/green]")
    else:
        console.print(f"[red]Unsupported format: {fmt}[/red]")
        raise typer.Exit(1)


@app.command()
def version() -> None:
    """Show the Society version."""
    console.print("[bold bright_white]Society[/bold bright_white] v0.1.0")
    console.print("[dim]A game of economics, deception, and papillomaviruses[/dim]")


if __name__ == "__main__":
    app()
