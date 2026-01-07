"""
Config command - Manage AutoCoder configuration via CLI.

Author: AutoCoder Development Team
Version: 1.0.0
"""

import sys
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.security import get_env_handler, get_secrets_manager, SecretType

app = typer.Typer()
console = Console()


@app.command()
def set(
    key: str = typer.Argument(..., help="Configuration key"),
    value: str = typer.Argument(..., help="Configuration value"),
    secret: bool = typer.Option(False, "--secret", "-s", help="Store as secret (encrypted)"),
):
    """
    Set configuration value.

    Examples:
        autocoder config set ANTHROPIC_API_KEY sk-ant-xxx --secret
        autocoder config set API_PORT 8000
    """
    try:
        if secret:
            # Store as secret
            secrets = get_secrets_manager()
            secrets.set(key, value, SecretType.API_KEY)
            console.print(f"[green]✓[/green] Secret [bold]{key}[/bold] stored securely")
        else:
            # Store as env variable
            env = get_env_handler()
            env.set(key, value, persist=True)
            console.print(f"[green]✓[/green] Configuration [bold]{key}[/bold] set")

    except Exception as e:
        console.print(f"[red]Error:[/red] Could not set configuration: {e}")
        raise typer.Exit(code=1)


@app.command()
def get(
    key: str = typer.Argument(..., help="Configuration key"),
    show_value: bool = typer.Option(False, "--show-value", "-v", help="Show actual value (not masked)"),
):
    """
    Get configuration value.

    Examples:
        autocoder config get ANTHROPIC_API_KEY
        autocoder config get API_PORT --show-value
    """
    try:
        # Try secrets first
        secrets = get_secrets_manager()
        value = secrets.get(key)

        if not value:
            # Try env
            env = get_env_handler()
            value = env.get(key)

        if value:
            if show_value:
                console.print(f"[bold]{key}[/bold] = {value}")
            else:
                masked = secrets.mask_value(value)
                console.print(f"[bold]{key}[/bold] = {masked}")
        else:
            console.print(f"[yellow]Configuration [bold]{key}[/bold] not found[/yellow]")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def list(
    secrets_only: bool = typer.Option(False, "--secrets", "-s", help="Show secrets only"),
):
    """
    List all configuration.

    Shows all configuration values (masked by default).
    """
    try:
        if secrets_only:
            secrets = get_secrets_manager()
            secret_list = secrets.list_secrets()

            table = Table(title="Secrets")
            table.add_column("Name", style="cyan")
            table.add_column("Type", style="magenta")
            table.add_column("Set", style="green")

            for secret in secret_list:
                table.add_row(
                    secret["name"],
                    secret["secret_type"],
                    "✓" if secret["is_set"] else "✗"
                )

            console.print(table)
        else:
            env = get_env_handler()

            console.print("[bold]Environment Variables:[/bold]")

            # Show known vars
            for var_name in ["ANTHROPIC_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY",
                             "OLLAMA_HOST", "API_HOST", "API_PORT", "LOG_LEVEL"]:
                value = env.get(var_name)
                if value:
                    console.print(f"  [cyan]{var_name}[/cyan]: {value}")
                else:
                    console.print(f"  [dim]{var_name}: (not set)[/dim]")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def validate():
    """
    Validate configuration.

    Checks all required configuration values are set and valid.
    """
    try:
        env = get_env_handler()
        validation = env.validate()

        if validation["valid"]:
            console.print("[bold green]✓ Configuration valid![/bold green]")
        else:
            console.print("[bold yellow]⚠ Configuration has issues:[/bold yellow]\n")

            for error in validation["errors"]:
                console.print(f"  [red]✗[/red] {error}")

            for warning in validation["warnings"]:
                console.print(f"  [yellow]![/yellow] {warning}")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
