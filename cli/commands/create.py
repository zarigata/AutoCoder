"""
Create command - Create new AutoCoder projects via CLI.

Author: AutoCoder Development Team
Version: 1.0.0
"""

from typing import Optional
import httpx
import typer
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel

app = typer.Typer()
console = Console()


@app.command()
def project(
    name: Optional[str] = typer.Option(None, "--name", "-n", help="Project name"),
    requirements: Optional[str] = typer.Option(None, "--requirements", "-r", help="Project requirements"),
    tech_stack: Optional[str] = typer.Option(None, "--tech-stack", "-t", help="Technology stack"),
    constraints: Optional[str] = typer.Option(None, "--constraints", "-c", help="Project constraints"),
    interactive: bool = typer.Option(True, "--interactive/--no-interactive", "-i/-I", help="Interactive mode"),
):
    """
    Create a new AutoCoder project.

    Examples:
        autocoder create project --name "My API" --requirements "REST API with authentication"
        autocoder create project  # Interactive mode
    """
    console.print("[bold cyan]Creating New AutoCoder Project[/bold cyan]\n")

    # Interactive prompts if values not provided
    if interactive or not all([name, requirements]):
        if not name:
            name = Prompt.ask("[bold]Project Name[/bold]", default="My AutoCoder Project")

        if not requirements:
            console.print("\n[bold]Project Requirements[/bold]")
            console.print("[dim]Describe what you want to build (be specific)[/dim]")
            requirements = Prompt.ask("Requirements")

        if not tech_stack:
            console.print("\n[bold]Technology Stack[/bold] [dim](optional)[/dim]")
            console.print("[dim]e.g., Python + FastAPI, React + TypeScript[/dim]")
            tech_stack = Prompt.ask("Tech Stack", default="")

        if not constraints:
            console.print("\n[bold]Constraints[/bold] [dim](optional)[/dim]")
            console.print("[dim]e.g., Must use PostgreSQL, No external dependencies[/dim]")
            constraints = Prompt.ask("Constraints", default="")

    # Create project
    try:
        console.print("\n[bold]Creating project...[/bold]")

        payload = {
            "name": name,
            "requirements": requirements,
        }

        if tech_stack:
            payload["tech_stack"] = tech_stack
        if constraints:
            payload["constraints"] = constraints

        response = httpx.post(
            "http://localhost:8000/api/v1/projects",
            json=payload,
            timeout=30.0
        )
        response.raise_for_status()

        project = response.json()

        console.print(Panel(
            f"[bold green]Project Created Successfully! ✨[/bold green]\n\n"
            f"[bold]Project ID:[/bold] {project['id']}\n"
            f"[bold]Name:[/bold] {project['name']}\n"
            f"[bold]Status:[/bold] {project['status']}\n\n"
            f"[dim]Next steps:[/dim]\n"
            f"1. Generate plan: [cyan]autocoder plan generate {project['id']}[/cyan]\n"
            f"2. Review and approve plan\n"
            f"3. Start execution: [cyan]autocoder run {project['id']}[/cyan]",
            title="Success",
            border_style="green"
        ))

        # Ask if user wants to generate plan now
        if interactive and Confirm.ask("\n[bold]Generate plan now?[/bold]", default=True):
            console.print("\n[bold]Generating plan...[/bold]")

            plan_response = httpx.post(
                f"http://localhost:8000/api/v1/projects/{project['id']}/generate-plan",
                timeout=120.0
            )
            plan_response.raise_for_status()

            console.print("[green]✓[/green] Plan generated successfully!")
            console.print(f"Review plan: [cyan]autocoder plan view {project['id']}[/cyan]")

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not create project: {e}")
        console.print("Make sure the AutoCoder API server is running.")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
