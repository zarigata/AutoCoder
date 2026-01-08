"""
Control commands - Pause, resume, stop execution via CLI.

Author: AutoCoder Development Team
Version: 1.0.0
"""

import httpx
import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm

app = typer.Typer()
console = Console()


@app.command()
def pause(
    project_id: int = typer.Argument(..., help="Project ID"),
):
    """
    Pause project execution.

    Pauses the currently running execution. Can be resumed later.

    Examples:
        autocoder pause 1
    """
    console.print(f"[bold yellow]Pausing Project {project_id}[/bold yellow]\n")

    try:
        response = httpx.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/pause",
            timeout=30.0
        )
        response.raise_for_status()

        console.print(Panel(
            "[bold yellow]⏸️  Execution Paused[/bold yellow]\n\n"
            f"Project {project_id} execution has been paused.\n\n"
            f"Resume: [cyan]autocoder resume {project_id}[/cyan]\n"
            f"Stop: [cyan]autocoder stop {project_id}[/cyan]",
            title="Paused",
            border_style="yellow"
        ))

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not pause execution: {e}")
        raise typer.Exit(code=1)


@app.command()
def resume(
    project_id: int = typer.Argument(..., help="Project ID"),
):
    """
    Resume paused execution.

    Resumes a previously paused execution.

    Examples:
        autocoder resume 1
    """
    console.print(f"[bold cyan]Resuming Project {project_id}[/bold cyan]\n")

    try:
        response = httpx.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/resume",
            timeout=30.0
        )
        response.raise_for_status()

        console.print(Panel(
            "[bold green]▶️  Execution Resumed[/bold green]\n\n"
            f"Project {project_id} execution has been resumed.\n\n"
            f"Check status: [cyan]autocoder status {project_id}[/cyan]\n"
            f"View logs: [cyan]autocoder logs {project_id} --follow[/cyan]",
            title="Resumed",
            border_style="green"
        ))

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not resume execution: {e}")
        raise typer.Exit(code=1)


@app.command()
def stop(
    project_id: int = typer.Argument(..., help="Project ID"),
    force: bool = typer.Option(False, "--force", "-f", help="Force stop without confirmation"),
):
    """
    Stop project execution.

    Stops the currently running execution. This cannot be undone.

    Examples:
        autocoder stop 1
        autocoder stop 1 --force
    """
    console.print(f"[bold red]Stopping Project {project_id}[/bold red]\n")

    if not force:
        if not Confirm.ask("[bold]Are you sure you want to stop execution?[/bold] This cannot be undone.", default=False):
            console.print("[yellow]Stop cancelled[/yellow]")
            return

    try:
        response = httpx.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/stop",
            timeout=30.0
        )
        response.raise_for_status()

        console.print(Panel(
            "[bold red]⏹️  Execution Stopped[/bold red]\n\n"
            f"Project {project_id} execution has been stopped.\n\n"
            f"Check status: [cyan]autocoder status {project_id}[/cyan]",
            title="Stopped",
            border_style="red"
        ))

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not stop execution: {e}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
