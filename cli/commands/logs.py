"""
Logs command - View project execution logs via CLI.

Author: AutoCoder Development Team
Version: 1.0.0
"""

import time
from typing import Optional
import httpx
import typer
from rich.console import Console
from rich.live import Live
from rich.text import Text

app = typer.Typer()
console = Console()


@app.command()
def show(
    project_id: int = typer.Argument(..., help="Project ID"),
    follow: bool = typer.Option(False, "--follow", "-f", help="Follow logs in real-time"),
    tail: int = typer.Option(50, "--tail", "-n", help="Number of lines to show"),
    level: Optional[str] = typer.Option(None, "--level", "-l", help="Filter by log level (INFO/WARNING/ERROR)"),
):
    """
    View project logs.

    Shows execution logs with optional filtering and real-time following.

    Examples:
        autocoder logs 1
        autocoder logs 1 --follow
        autocoder logs 1 --tail 100
        autocoder logs 1 --level ERROR
    """
    try:
        console.print(f"[bold cyan]Logs for Project {project_id}[/bold cyan]\n")

        if follow:
            console.print("[dim]Following logs... (Press Ctrl+C to stop)[/dim]\n")
            _follow_logs(project_id, level)
        else:
            _show_logs(project_id, tail, level)

    except KeyboardInterrupt:
        console.print("\n[yellow]Stopped following logs[/yellow]")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


def _show_logs(project_id: int, tail: int, level: Optional[str]):
    """Show recent logs."""
    try:
        params = {
            "tail": tail,
        }
        if level:
            params["level"] = level

        response = httpx.get(
            f"http://localhost:8000/api/v1/projects/{project_id}/logs",
            params=params,
            timeout=30.0
        )
        response.raise_for_status()

        logs = response.json()

        if not logs:
            console.print("[yellow]No logs available yet[/yellow]")
            return

        for log_entry in logs:
            _print_log_entry(log_entry)

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not fetch logs: {e}")
        raise typer.Exit(code=1)


def _follow_logs(project_id: int, level: Optional[str]):
    """Follow logs in real-time."""
    last_timestamp = None

    while True:
        try:
            params = {}
            if last_timestamp:
                params["after"] = last_timestamp
            if level:
                params["level"] = level

            response = httpx.get(
                f"http://localhost:8000/api/v1/projects/{project_id}/logs",
                params=params,
                timeout=30.0
            )
            response.raise_for_status()

            logs = response.json()

            for log_entry in logs:
                _print_log_entry(log_entry)
                last_timestamp = log_entry.get("timestamp")

            time.sleep(1)  # Poll every second

        except httpx.HTTPError:
            # Connection error, wait and retry
            time.sleep(2)
            continue


def _print_log_entry(log_entry: dict):
    """Print a single log entry with formatting."""
    level = log_entry.get("level", "INFO")
    message = log_entry.get("message", "")
    timestamp = log_entry.get("timestamp", "")
    source = log_entry.get("source", "system")

    # Color based on level
    level_colors = {
        "DEBUG": "dim",
        "INFO": "cyan",
        "WARNING": "yellow",
        "ERROR": "red",
        "CRITICAL": "bold red",
    }
    color = level_colors.get(level, "white")

    # Format timestamp
    time_str = timestamp[:19] if timestamp else ""

    # Print formatted log
    console.print(
        f"[dim]{time_str}[/dim] "
        f"[{color}]{level:8}[/{color}] "
        f"[dim]{source:12}[/dim] "
        f"{message}"
    )


if __name__ == "__main__":
    app()
