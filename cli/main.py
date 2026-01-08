"""
AutoCoder CLI - Command-line interface for AutoCoder.

Main entry point for the CLI application using Typer.

Usage:
    autocoder --help
    autocoder create --name "My Project" --requirements "Build a REST API"
    autocoder run <project_id>
    autocoder status <project_id>
    autocoder config set ANTHROPIC_API_KEY sk-ant-xxx

Author: AutoCoder Development Team
Version: 1.0.0
"""

import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich import print as rprint

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from cli.commands import create, run, status, config, plan, logs, control


# Create Typer app
app = typer.Typer(
    name="autocoder",
    help="AutoCoder - Autonomous Code Generation System",
    add_completion=False,
)

# Add command groups
app.add_typer(create.app, name="create", help="Create new project")
app.add_typer(run.app, name="run", help="Run project execution")
app.add_typer(status.app, name="status", help="Check project status")
app.add_typer(config.app, name="config", help="Manage configuration")
app.add_typer(plan.app, name="plan", help="Manage project plans")
app.add_typer(logs.app, name="logs", help="View project logs")

# Add control commands at root level
app.command("pause", help="Pause project execution")(control.pause)
app.command("resume", help="Resume paused execution")(control.resume)
app.command("stop", help="Stop project execution")(control.stop)

# Console for rich output
console = Console()


@app.command()
def version():
    """Show AutoCoder version."""
    rprint("[bold cyan]AutoCoder[/bold cyan] version [green]1.0.0[/green]")
    rprint("Autonomous Code Generation System")


@app.command()
def health():
    """
    Check AutoCoder system health.

    Verifies API server, database, and dependencies.
    """
    import httpx
    from rich.panel import Panel

    console.print("[bold]Checking AutoCoder Health...[/bold]\n")

    # Check API server
    try:
        response = httpx.get("http://localhost:8000/health", timeout=5.0)
        if response.status_code == 200:
            console.print("✅ [green]API Server:[/green] Running")
        else:
            console.print("❌ [red]API Server:[/red] Error")
    except Exception as e:
        console.print(f"❌ [red]API Server:[/red] Not running ({e})")

    # Check database
    try:
        db_path = Path("data/autocoder.db")
        if db_path.exists():
            console.print(f"✅ [green]Database:[/green] Found at {db_path}")
        else:
            console.print("⚠️  [yellow]Database:[/yellow] Not found")
    except Exception as e:
        console.print(f"❌ [red]Database:[/red] Error ({e})")

    # Check dependencies
    deps = ["httpx", "typer", "rich"]
    all_installed = True

    for dep in deps:
        try:
            __import__(dep)
            console.print(f"✅ [green]{dep}:[/green] Installed")
        except ImportError:
            console.print(f"❌ [red]{dep}:[/red] Not installed")
            all_installed = False

    if all_installed:
        console.print(
            Panel(
                "[bold green]All systems operational! ✨[/bold green]",
                title="Health Check",
                border_style="green",
            )
        )
    else:
        console.print(
            Panel(
                "[bold yellow]Some dependencies missing[/bold yellow]",
                title="Health Check",
                border_style="yellow",
            )
        )


@app.command()
def list(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """
    List all projects.

    Shows all AutoCoder projects with their status.

    Examples:
        autocoder list
        autocoder list --json
    """
    import httpx
    import json as json_lib

    try:
        response = httpx.get("http://localhost:8000/api/v1/projects", timeout=10.0)
        response.raise_for_status()

        projects = response.json()

        if json_output:
            console.print(json_lib.dumps(projects, indent=2))
            return

        if not projects:
            console.print("[yellow]No projects found.[/yellow]")
            console.print("Create a new project with: [cyan]autocoder create project[/cyan]")
            return

        # Create table
        table = Table(title="AutoCoder Projects")

        table.add_column("ID", style="cyan", no_wrap=True)
        table.add_column("Name", style="magenta")
        table.add_column("Status", style="green")
        table.add_column("Created", style="blue")

        for project in projects:
            status_color = {
                "planning": "yellow",
                "executing": "cyan",
                "completed": "green",
                "failed": "red",
            }.get(project.get("status", "unknown"), "white")

            table.add_row(
                str(project.get("id", "")),
                project.get("name", ""),
                f"[{status_color}]{project.get('status', 'unknown')}[/{status_color}]",
                project.get("created_at", "")[:10] if project.get("created_at") else "",
            )

        console.print(table)

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not fetch projects: {e}")
        console.print("Make sure the AutoCoder API server is running.")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def delete(
    project_id: int = typer.Argument(..., help="Project ID to delete"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
):
    """
    Delete a project.

    Permanently deletes a project and all its data.

    Examples:
        autocoder delete 1
        autocoder delete 1 --force
    """
    import httpx
    from rich.prompt import Confirm

    if not force:
        if not Confirm.ask(f"[bold red]Are you sure you want to delete project {project_id}?[/bold red] This cannot be undone.", default=False):
            console.print("[yellow]Delete cancelled[/yellow]")
            return

    try:
        response = httpx.delete(
            f"http://localhost:8000/api/v1/projects/{project_id}",
            timeout=30.0
        )
        response.raise_for_status()

        console.print(f"[green]✓[/green] Project {project_id} deleted successfully")

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not delete project: {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.callback()
def callback():
    """
    AutoCoder CLI - Autonomous Code Generation System

    Create, manage, and execute autonomous code generation projects.
    """
    pass


def main():
    """Main entry point for CLI."""
    app()


if __name__ == "__main__":
    main()
