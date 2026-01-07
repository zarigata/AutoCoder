"""
Run command - Execute AutoCoder projects via CLI.

Author: AutoCoder Development Team
Version: 1.0.0
"""

import time
from typing import Optional
import httpx
import typer
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

app = typer.Typer()
console = Console()


@app.command()
def project(
    project_id: int = typer.Argument(..., help="Project ID to run"),
    no_gui: bool = typer.Option(False, "--no-gui", help="Run without GUI (CLI only)"),
    watch: bool = typer.Option(True, "--watch/--no-watch", help="Watch execution progress"),
):
    """
    Run AutoCoder project execution.

    Starts the autonomous execution of a project plan.

    Examples:
        autocoder run 1
        autocoder run 1 --no-gui --watch
    """
    console.print(f"[bold cyan]Starting Project Execution[/bold cyan] [dim](ID: {project_id})[/dim]\n")

    try:
        # Check project status
        response = httpx.get(
            f"http://localhost:8000/api/v1/projects/{project_id}",
            timeout=10.0
        )
        response.raise_for_status()

        project = response.json()

        console.print(f"[bold]Project:[/bold] {project['name']}")
        console.print(f"[bold]Status:[/bold] {project['status']}\n")

        # Check if plan is approved
        if project['status'] != 'plan_approved':
            console.print("[yellow]Warning:[/yellow] Plan not approved yet.")
            console.print(f"Current status: {project['status']}")

            if project['status'] == 'planning':
                console.print("\nPlease approve the plan first:")
                console.print(f"  [cyan]autocoder plan view {project_id}[/cyan]")
                console.print(f"  [cyan]autocoder plan approve {project_id}[/cyan]")
                raise typer.Exit(code=1)

        # Start execution
        console.print("[bold]Starting execution...[/bold]\n")

        exec_response = httpx.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/execute",
            timeout=10.0
        )
        exec_response.raise_for_status()

        console.print("[green]✓[/green] Execution started!")

        if watch:
            console.print("\n[dim]Watching execution progress... (Press Ctrl+C to stop watching)[/dim]\n")
            _watch_execution(project_id)
        else:
            console.print(f"\nCheck status: [cyan]autocoder status {project_id}[/cyan]")

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not start execution: {e}")
        raise typer.Exit(code=1)
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Stopped watching[/yellow] (execution continues in background)")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


def _watch_execution(project_id: int):
    """Watch execution progress in real-time."""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        task = progress.add_task("[cyan]Executing...", total=None)

        last_status = None

        while True:
            try:
                # Get current status
                response = httpx.get(
                    f"http://localhost:8000/api/v1/projects/{project_id}",
                    timeout=10.0
                )
                response.raise_for_status()

                project = response.json()
                current_status = project['status']

                if current_status != last_status:
                    progress.update(task, description=f"[cyan]Status: {current_status}")
                    last_status = current_status

                # Check if completed
                if current_status in ['completed', 'failed']:
                    if current_status == 'completed':
                        console.print("\n[bold green]✓ Execution completed successfully![/bold green]")
                    else:
                        console.print("\n[bold red]✗ Execution failed[/bold red]")

                    console.print(f"\nView details: [cyan]autocoder status {project_id}[/cyan]")
                    break

                time.sleep(2)  # Poll every 2 seconds

            except httpx.HTTPError:
                console.print("\n[red]Error:[/red] Lost connection to server")
                break
            except Exception as e:
                console.print(f"\n[red]Error:[/red] {e}")
                break


if __name__ == "__main__":
    app()
