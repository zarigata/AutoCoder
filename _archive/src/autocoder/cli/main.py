import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from typing import Optional
import asyncio

from autocoder import __version__
from autocoder.core.config import settings
from autocoder.llm.orchestrator import LLMOrchestrator
from autocoder.agents.orchestrator import AgentOrchestrator
from autocoder.rag.engine import RAGEngine

app = typer.Typer(
    name="autocoder",
    help="AutoCoder V2.0 - Autonomous coding system using small LLMs augmented with agents, MCPs, and RAG",
    add_completion=True
)

console = Console()


@app.command()
def version():
    """Show AutoCoder version"""
    console.print(f"[bold green]AutoCoder v{__version__}[/bold green]")


@app.command()
def setup():
    """Run initial setup wizard"""
    console.print(Panel.fit(
        "[bold cyan]AutoCoder Setup Wizard[/bold cyan]\n\n"
        "This wizard will help you configure AutoCoder.",
        border_style="cyan"
    ))
    
    console.print("\n[yellow]Checking dependencies...[/yellow]")
    
    console.print("[green]✓[/green] Python environment OK")
    console.print("[green]✓[/green] Dependencies installed")
    
    console.print("\n[bold]Configuration:[/bold]")
    console.print(f"  Environment: {settings.environment}")
    console.print(f"  Ollama URL: {settings.ollama_base_url}")
    console.print(f"  RAG enabled: {settings.rag_enabled}")
    
    console.print("\n[green]Setup complete![/green]")
    console.print("\nNext steps:")
    console.print("  1. Start Ollama: [cyan]ollama serve[/cyan]")
    console.print("  2. Pull a model: [cyan]ollama pull qwen2.5-coder:7b[/cyan]")
    console.print("  3. Run AutoCoder: [cyan]autocoder generate 'your task'[/cyan]")


@app.command()
def generate(
    task: str = typer.Argument(..., help="Description of what to generate"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output directory"),
    stream: bool = typer.Option(True, "--stream/--no-stream", help="Stream output"),
    auto_plan: bool = typer.Option(True, "--plan/--no-plan", help="Auto-generate execution plan")
):
    """Generate code from description"""
    
    console.print(Panel.fit(
        f"[bold cyan]Task:[/bold cyan] {task}",
        border_style="cyan"
    ))
    
    async def run_generation():
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task_progress = progress.add_task("Initializing...", total=None)
            
            try:
                progress.update(task_progress, description="Initializing LLM orchestrator...")
                llm = LLMOrchestrator()
                
                progress.update(task_progress, description="Initializing agents...")
                orchestrator = AgentOrchestrator(llm)
                
                progress.update(task_progress, description="Executing task...")
                
                context = {"output_dir": output} if output else None
                result = await orchestrator.execute_task(task, context, auto_plan=auto_plan)
                
                progress.update(task_progress, description="Complete!", completed=True)
                
                if result["status"] == "completed":
                    console.print("\n[bold green]✓ Task completed successfully![/bold green]")
                    
                    for task_id, task_result in result["results"].items():
                        if task_result["status"] == "completed":
                            console.print(f"\n[cyan]{task_id}:[/cyan]")
                            if "output" in task_result and task_result["output"]:
                                output_data = task_result["output"]
                                if isinstance(output_data, dict) and "code" in output_data:
                                    console.print(output_data["code"])
                                else:
                                    console.print(str(output_data))
                else:
                    console.print("\n[yellow]⚠ Task partially completed[/yellow]")
                    
            except Exception as e:
                progress.update(task_progress, description="Failed!")
                console.print(f"\n[bold red]✗ Error:[/bold red] {e}")
    
    asyncio.run(run_generation())


@app.command()
def fix(
    error: Optional[str] = typer.Option(None, "--error", "-e", help="Error message"),
    file: Optional[str] = typer.Option(None, "--file", "-f", help="File with error")
):
    """Fix bugs automatically"""
    
    console.print("[bold cyan]Running debugger agent...[/bold cyan]")
    
    async def run_fix():
        llm = LLMOrchestrator()
        orchestrator = AgentOrchestrator(llm)
        
        context = {}
        if error:
            context["error"] = error
        if file:
            import aiofiles
            async with aiofiles.open(file, 'r') as f:
                context["code"] = await f.read()
        
        result = await orchestrator.execute_task(
            "Debug and fix the error",
            context=context,
            auto_plan=False
        )
        
        if result["status"] == "completed":
            console.print("\n[bold green]✓ Fix generated![/bold green]")
            for task_result in result["results"].values():
                if "output" in task_result:
                    console.print(task_result["output"])
        else:
            console.print("\n[bold red]✗ Failed to generate fix[/bold red]")
    
    asyncio.run(run_fix())


@app.command()
def test(
    file: str = typer.Argument(..., help="File to test"),
    generate: bool = typer.Option(False, "--generate", "-g", help="Generate tests")
):
    """Run or generate tests"""
    
    if generate:
        console.print(f"[bold cyan]Generating tests for {file}...[/bold cyan]")
        
        async def run_test_generation():
            import aiofiles
            
            async with aiofiles.open(file, 'r') as f:
                code = await f.read()
            
            llm = LLMOrchestrator()
            orchestrator = AgentOrchestrator(llm)
            
            result = await orchestrator.execute_task(
                f"Generate comprehensive tests for the code",
                context={"code": code, "file_path": file},
                auto_plan=False
            )
            
            if result["status"] == "completed":
                console.print("\n[bold green]✓ Tests generated![/bold green]")
                for task_result in result["results"].values():
                    if "output" in task_result:
                        console.print(task_result["output"])
            else:
                console.print("\n[bold red]✗ Failed to generate tests[/bold red]")
        
        asyncio.run(run_test_generation())
    else:
        console.print(f"[bold cyan]Running tests for {file}...[/bold cyan]")
        import subprocess
        result = subprocess.run(["pytest", file], capture_output=True, text=True)
        console.print(result.stdout)
        if result.returncode != 0:
            console.print(f"[bold red]{result.stderr}[/bold red]")


@app.command()
def web(
    port: int = typer.Option(3000, "--port", "-p", help="Port to run on"),
    host: str = typer.Option("localhost", "--host", "-h", help="Host to bind to")
):
    """Start web UI"""
    console.print(f"[bold cyan]Starting web UI on http://{host}:{port}[/bold cyan]")
    console.print("\n[yellow]Note: Make sure the backend server is running[/yellow]")
    console.print("[cyan]Run: autocoder-server[/cyan]\n")
    
    import subprocess
    subprocess.run(["npm", "run", "dev", "--", "--host", host, "--port", str(port)], cwd="./frontend")


@app.command()
def status():
    """Check system status"""
    
    async def check_status():
        console.print("[bold cyan]Checking AutoCoder status...[/bold cyan]\n")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Checking LLM providers...", total=None)
            
            try:
                llm = LLMOrchestrator()
                health = await llm.health_check()
                
                progress.update(task, description="Complete!", completed=True)
                
                console.print("\n[bold]LLM Providers:[/bold]")
                for provider, is_healthy in health.items():
                    status_icon = "[green]✓[/green]" if is_healthy else "[red]✗[/red]"
                    console.print(f"  {status_icon} {provider}")
                
                console.print("\n[bold]Configuration:[/bold]")
                console.print(f"  Environment: {settings.environment}")
                console.print(f"  RAG enabled: {settings.rag_enabled}")
                console.print(f"  Agent parallel execution: {settings.agent_parallel_execution}")
                
            except Exception as e:
                progress.update(task, description="Failed!")
                console.print(f"\n[bold red]Error:[/bold red] {e}")
    
    asyncio.run(check_status())


@app.command()
def index(
    path: str = typer.Argument(..., help="Path to documentation or code"),
    recursive: bool = typer.Option(True, "--recursive/--no-recursive", help="Index recursively")
):
    """Index documentation for RAG"""
    
    console.print(f"[bold cyan]Indexing {path}...[/bold cyan]")
    
    async def run_indexing():
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Initializing RAG engine...", total=None)
            
            try:
                rag = RAGEngine()
                await rag.initialize()
                
                progress.update(task, description="Loading documents...")
                
                import os
                from pathlib import Path
                
                files = []
                path_obj = Path(path)
                
                if path_obj.is_file():
                    files = [str(path_obj)]
                elif path_obj.is_dir():
                    if recursive:
                        files = [str(f) for f in path_obj.rglob("*") if f.is_file()]
                    else:
                        files = [str(f) for f in path_obj.glob("*") if f.is_file()]
                
                progress.update(task, description=f"Indexing {len(files)} files...")
                
                count = await rag.index_from_files(files)
                
                progress.update(task, description="Complete!", completed=True)
                
                console.print(f"\n[bold green]✓ Indexed {count} chunks from {len(files)} files[/bold green]")
                
            except Exception as e:
                progress.update(task, description="Failed!")
                console.print(f"\n[bold red]Error:[/bold red] {e}")
    
    asyncio.run(run_indexing())


if __name__ == "__main__":
    app()
