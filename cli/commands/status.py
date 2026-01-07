"""
Status command - Check AutoCoder project status via CLI.

Author: AutoCoder Development Team
Version: 1.0.0
"""

import httpx
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

app = typer.Typer()
console = Console()


@app.command()
def project(
    project_id: int = typer.Argument(..., help="Project ID"),
    detailed: bool = typer.Option(False, "--detailed", "-d", help="Show detailed information"),
):
    """
    Check project status.

    Shows current execution status, progress, and task information.

    Examples:
        autocoder status 1
        autocoder status 1 --detailed
    """
    try:
        # Get project info
        response = httpx.get(
            f"http://localhost:8000/api/v1/projects/{project_id}",
            timeout=10.0
        )
        response.raise_for_status()

        project = response.json()

        # Display basic info
        status_color = {
            "planning": "yellow",
            "plan_approved": "cyan",
            "executing": "blue",
            "completed": "green",
            "failed": "red",
        }.get(project['status'], "white")

        console.print(Panel(
            f"[bold]Name:[/bold] {project['name']}\n"
            f"[bold]ID:[/bold] {project['id']}\n"
            f"[bold]Status:[/bold] [{status_color}]{project['status']}[/{status_color}]\n"
            f"[bold]Created:[/bold] {project.get('created_at', 'N/A')[:19]}",
            title=f"Project {project_id}",
            border_style=status_color
        ))

        if detailed:
            console.print("\n[bold]Requirements:[/bold]")
            console.print(project.get('requirements', 'N/A'))

            if project.get('tech_stack'):
                console.print(f"\n[bold]Tech Stack:[/bold] {project['tech_stack']}")

            if project.get('constraints'):
                console.print(f"\n[bold]Constraints:[/bold] {project['constraints']}")

        # Get execution info if available
        if project['status'] in ['executing', 'completed', 'failed']:
            _show_execution_status(project_id, detailed)

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not fetch status: {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


def _show_execution_status(project_id: int, detailed: bool = False):
    """Show execution status information."""
    try:
        # This would call execution status endpoint
        # For now, we'll show placeholder
        console.print("\n[bold]Execution Status:[/bold]")
        console.print("[dim]Detailed execution tracking coming soon...[/dim]")

    except Exception as e:
        console.print(f"[dim]Could not fetch execution details: {e}[/dim]")


if __name__ == "__main__":
    app()
