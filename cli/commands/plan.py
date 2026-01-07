"""
Plan command - Manage project plans via CLI.

Author: AutoCoder Development Team
Version: 1.0.0
"""

import httpx
import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Confirm

app = typer.Typer()
console = Console()


@app.command()
def generate(
    project_id: int = typer.Argument(..., help="Project ID"),
):
    """
    Generate project plan.

    Uses AI to generate a detailed project plan from requirements.

    Examples:
        autocoder plan generate 1
    """
    console.print(f"[bold cyan]Generating Plan for Project {project_id}[/bold cyan]\n")

    try:
        response = httpx.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/generate-plan",
            timeout=120.0
        )
        response.raise_for_status()

        console.print("[green]✓[/green] Plan generated successfully!\n")
        console.print(f"View plan: [cyan]autocoder plan view {project_id}[/cyan]")
        console.print(f"Approve plan: [cyan]autocoder plan approve {project_id}[/cyan]")

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not generate plan: {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def view(
    project_id: int = typer.Argument(..., help="Project ID"),
    format: str = typer.Option("markdown", "--format", "-f", help="Output format (markdown/json)"),
):
    """
    View project plan.

    Displays the generated plan in readable format.

    Examples:
        autocoder plan view 1
        autocoder plan view 1 --format json
    """
    try:
        response = httpx.get(
            f"http://localhost:8000/api/v1/projects/{project_id}/plan",
            timeout=30.0
        )
        response.raise_for_status()

        plan = response.json()

        if format == "markdown":
            # Display markdown content
            if "markdown_content" in plan:
                md = Markdown(plan["markdown_content"])
                console.print(md)
            else:
                console.print("[yellow]Markdown content not available[/yellow]")

        elif format == "json":
            import json
            console.print(json.dumps(plan, indent=2))

        else:
            console.print(f"[red]Unknown format:[/red] {format}")

    except httpx.HTTPError as e:
        if e.response.status_code == 404:
            console.print(f"[yellow]No plan found for project {project_id}[/yellow]")
            console.print(f"Generate plan: [cyan]autocoder plan generate {project_id}[/cyan]")
        else:
            console.print(f"[red]Error:[/red] Could not fetch plan: {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def approve(
    project_id: int = typer.Argument(..., help="Project ID"),
    feedback: str = typer.Option(None, "--feedback", "-f", help="Optional feedback for plan"),
):
    """
    Approve project plan.

    Approves the plan and marks project ready for execution.

    Examples:
        autocoder plan approve 1
        autocoder plan approve 1 --feedback "Looks great!"
    """
    console.print(f"[bold]Approving Plan for Project {project_id}[/bold]\n")

    if not Confirm.ask("[bold]Are you sure you want to approve this plan?[/bold]", default=True):
        console.print("[yellow]Plan approval cancelled[/yellow]")
        return

    try:
        payload = {
            "approved": True,
        }

        if feedback:
            payload["feedback"] = feedback

        response = httpx.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/approve-plan",
            json=payload,
            timeout=30.0
        )
        response.raise_for_status()

        console.print(Panel(
            "[bold green]✓ Plan Approved![/bold green]\n\n"
            f"Project is now ready for execution.\n"
            f"Start execution: [cyan]autocoder run {project_id}[/cyan]",
            title="Success",
            border_style="green"
        ))

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not approve plan: {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def reject(
    project_id: int = typer.Argument(..., help="Project ID"),
    feedback: str = typer.Option(None, "--feedback", "-f", help="Feedback for rejection"),
):
    """
    Reject project plan.

    Rejects the plan and requests regeneration.

    Examples:
        autocoder plan reject 1 --feedback "Needs more detail on authentication"
    """
    console.print(f"[bold]Rejecting Plan for Project {project_id}[/bold]\n")

    if not feedback:
        feedback = typer.prompt("Feedback (why rejected)")

    try:
        payload = {
            "approved": False,
            "feedback": feedback,
        }

        response = httpx.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/approve-plan",
            json=payload,
            timeout=30.0
        )
        response.raise_for_status()

        console.print(Panel(
            "[bold yellow]Plan Rejected[/bold yellow]\n\n"
            f"Feedback: {feedback}\n\n"
            f"Regenerate plan: [cyan]autocoder plan generate {project_id}[/cyan]",
            title="Rejected",
            border_style="yellow"
        ))

    except httpx.HTTPError as e:
        console.print(f"[red]Error:[/red] Could not reject plan: {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
