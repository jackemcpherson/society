"""Config command for managing Society game settings.

This module provides commands for viewing and modifying game configuration
options and environment settings.
"""

import os
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="config",
    help="View and manage game configuration.",
    invoke_without_command=True,
)

console = Console()


@app.callback(invoke_without_command=True)
def config_main(ctx: typer.Context) -> None:
    """Show current configuration."""
    if ctx.invoked_subcommand is not None:
        return

    from society.core.state import GameConfig

    console.rule("[bold]Society Configuration[/bold]")

    default_config = GameConfig()

    table = Table(title="Default Game Settings", border_style="bright_blue")
    table.add_column("Setting", style="cyan")
    table.add_column("Default", style="bright_white")
    table.add_column("Range", style="dim")

    table.add_row("Victory Threshold", str(default_config.victory_threshold), "20-50")
    table.add_row("God Reserve", str(default_config.god_reserve), "10-30")
    table.add_row("Negotiation Rounds", str(default_config.negotiation_rounds), "1-5")
    table.add_row("Max Rounds", str(default_config.max_rounds), "10+")
    table.add_row("Min Starting Wealth", str(default_config.min_starting_wealth), "1+")
    table.add_row("Max Starting Wealth", str(default_config.max_starting_wealth), "<=25")
    table.add_row("Challenge Penalty", str(default_config.challenge_penalty_blocks), "0+")

    console.print(table)

    flags_table = Table(title="Rule Variants", border_style="bright_yellow")
    flags_table.add_column("Flag", style="cyan")
    flags_table.add_column("Default", style="bright_white")
    flags_table.add_column("Description", style="dim")

    flags_table.add_row(
        "enforce_target_trading",
        str(default_config.enforce_target_trading),
        "Only allow trades with target industry",
    )
    flags_table.add_row(
        "public_wealth",
        str(default_config.public_wealth),
        "Make all wealth values visible",
    )
    flags_table.add_row(
        "hidden_house_allocation",
        str(default_config.hidden_house_allocation),
        "Hide house block amounts from players",
    )
    flags_table.add_row(
        "infection_announced_on_spread",
        str(default_config.infection_announced_on_spread),
        "Announce infection when it spreads",
    )
    flags_table.add_row(
        "allow_gifts",
        str(default_config.allow_gifts),
        "Permit one-sided transfers",
    )

    console.print(flags_table)

    env_table = Table(title="Environment Variables", border_style="bright_green")
    env_table.add_column("Variable", style="cyan")
    env_table.add_column("Value", style="bright_white")
    env_table.add_column("Status", style="dim")

    google_key = os.environ.get("GOOGLE_API_KEY")
    env_table.add_row(
        "GOOGLE_API_KEY",
        "***" + google_key[-4:] if google_key else "Not set",
        "[green]Set[/green]" if google_key else "[yellow]Not set[/yellow]",
    )

    db_path = os.environ.get("SOCIETY_DB_PATH", "data/games.db")
    env_table.add_row(
        "SOCIETY_DB_PATH",
        db_path,
        "[green]Default[/green]" if db_path == "data/games.db" else "[cyan]Custom[/cyan]",
    )

    console.print(env_table)


@app.command()
def show() -> None:
    """Display all configuration options with descriptions."""
    console.rule("[bold]Configuration Reference[/bold]")

    console.print("\n[bold bright_cyan]Core Settings[/bold bright_cyan]\n")
    console.print("[cyan]victory_threshold[/cyan] (20-50, default: 30)")
    console.print("  Number of blocks needed to declare victory.\n")

    console.print("[cyan]god_reserve[/cyan] (10-30, default: 15)")
    console.print("  Initial number of blocks in God's house reserve.\n")

    console.print("[cyan]negotiation_rounds[/cyan] (1-5, default: 3)")
    console.print("  Number of sub-rounds in each negotiation phase.\n")

    console.print("[cyan]max_rounds[/cyan] (10+, default: 50)")
    console.print("  Maximum rounds before game ends automatically.\n")

    console.print("[cyan]min_starting_wealth[/cyan] (1+, default: 5)")
    console.print("  Minimum blocks a player can start with.\n")

    console.print("[cyan]max_starting_wealth[/cyan] (<=25, default: 10)")
    console.print("  Maximum blocks a player can start with.\n")

    console.print("[cyan]challenge_penalty_blocks[/cyan] (0+, default: 5)")
    console.print("  Blocks lost when a false declaration is unchallenged.\n")

    console.print("\n[bold bright_yellow]Rule Variants[/bold bright_yellow]\n")

    console.print("[yellow]--enforce-target-trading[/yellow]")
    console.print("  When enabled, players can only trade with the target industry.\n")

    console.print("[yellow]--public-wealth[/yellow]")
    console.print("  When enabled, all player wealth values are visible.\n")

    console.print("[yellow]--hidden-house-allocation[/yellow] (default: enabled)")
    console.print("  When enabled, house block amounts are hidden from players.\n")

    console.print("[yellow]--infection-announced-on-spread[/yellow]")
    console.print("  When enabled, infection status becomes public when spread.\n")

    console.print("[yellow]--allow-gifts[/yellow]")
    console.print("  When enabled, players can make one-sided transfers.\n")


@app.command()
def env() -> None:
    """Show environment variable configuration."""
    console.rule("[bold]Environment Configuration[/bold]")

    env_vars = [
        ("GOOGLE_API_KEY", "API key for Gemini LLM agents", True),
        ("SOCIETY_DB_PATH", "Path to SQLite database (default: data/games.db)", False),
        ("SOCIETY_DEFAULT_PLAYERS", "Default player count (default: 4)", False),
        ("SOCIETY_DEFAULT_GOD_MODE", "Default God mode (default: random)", False),
        ("SOCIETY_VERBOSE", "Enable verbose output (default: false)", False),
    ]

    table = Table(title="Environment Variables", border_style="bright_cyan")
    table.add_column("Variable", style="cyan")
    table.add_column("Description", style="dim")
    table.add_column("Current Value", style="bright_white")
    table.add_column("Required", style="yellow")

    for var, desc, required in env_vars:
        value = os.environ.get(var)
        if var == "GOOGLE_API_KEY" and value:
            value = "***" + value[-4:]

        required_str = "[red]Yes[/red]" if required else "No"
        value_str = value or "[dim]Not set[/dim]"

        table.add_row(var, desc, value_str, required_str)

    console.print(table)

    console.print("\n[bold]To set environment variables:[/bold]")
    console.print("  [dim]export GOOGLE_API_KEY=your-api-key[/dim]")
    console.print("  [dim]export SOCIETY_DB_PATH=/path/to/games.db[/dim]")


@app.command()
def paths() -> None:
    """Show file paths used by Society."""
    console.rule("[bold]File Paths[/bold]")

    db_path = Path(os.environ.get("SOCIETY_DB_PATH", "data/games.db"))
    events_path = Path(__file__).parent.parent.parent.parent.parent / "data" / "events.json"

    table = Table(border_style="bright_cyan")
    table.add_column("File", style="cyan")
    table.add_column("Path", style="dim")
    table.add_column("Exists", style="bright_white")

    table.add_row(
        "Database",
        str(db_path),
        "[green]Yes[/green]" if db_path.exists() else "[yellow]No[/yellow]",
    )
    table.add_row(
        "Events",
        str(events_path),
        "[green]Yes[/green]" if events_path.exists() else "[red]No[/red]",
    )

    console.print(table)
