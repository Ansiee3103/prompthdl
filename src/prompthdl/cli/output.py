from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text

console = Console()


def print_header(text: str) -> None:
    console.print(f"\n[bold cyan]{text}[/bold cyan]")


def print_success(text: str) -> None:
    console.print(f"[bold green]✓[/bold green] {text}")


def print_error(text: str) -> None:
    console.print(f"[bold red]✗[/bold red] {text}")


def print_warning(text: str) -> None:
    console.print(f"[bold yellow]⚠[/bold yellow] {text}")


def print_info(text: str) -> None:
    console.print(f"[blue]ℹ[/blue] {text}")


def print_step(step: int, total: int, text: str) -> None:
    console.print(f"[bold cyan][{step}/{total}][/bold cyan] {text}")


def print_code(code: str, language: str = "verilog") -> None:
    from rich.syntax import Syntax

    syntax = Syntax(code, language, theme="monokai", line_numbers=True)
    console.print(syntax)


def print_panel(content: str, title: str, style: str = "cyan") -> None:
    panel = Panel(content, title=title, border_style=style)
    console.print(panel)


def print_verification_table(verification_result: Any) -> None:
    table = Table(title="Verification Results", show_header=True, header_style="bold cyan")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")

    if verification_result.compilation:
        comp = verification_result.compilation
        table.add_row(
            "Compilation",
            "[green]✓ Success[/green]" if comp.success else "[red]✗ Failed[/red]",
        )
        if comp.errors:
            table.add_row("Compilation Errors", str(len(comp.errors)))
        if comp.warnings:
            table.add_row("Compilation Warnings", str(len(comp.warnings)))

    if verification_result.simulation:
        sim = verification_result.simulation
        table.add_row(
            "Simulation",
            "[green]✓ Success[/green]" if sim.success else "[red]✗ Failed[/red]",
        )
        table.add_row(
            "Simulation Time",
            f"{sim.simulation_time:.2f}s",
        )

    table.add_row("Assertions Passed", str(verification_result.assertions_passed))
    table.add_row("Assertions Failed", str(verification_result.assertions_failed))

    if verification_result.error_type:
        table.add_row("Error Type", verification_result.error_type.value)

    console.print(table)


def print_signal_analysis(signal_analyses: list[Any]) -> None:
    if not signal_analyses:
        return

    table = Table(title="Signal Analysis", show_header=True, header_style="bold cyan")
    table.add_column("Signal", style="cyan")
    table.add_column("Transitions", justify="right")
    table.add_column("Initial", justify="center")
    table.add_column("Final", justify="center")
    table.add_column("Issues", style="yellow")

    for analysis in signal_analyses:
        issues_str = "; ".join(analysis.issues) if analysis.issues else "None"
        table.add_row(
            analysis.signal_name,
            str(analysis.transitions),
            analysis.initial_value or "N/A",
            analysis.final_value or "N/A",
            issues_str,
        )

    console.print(table)


def print_iteration_summary(iteration: int, success: bool, mode: str) -> None:
    status_icon = "✓" if success else "✗"
    status_color = "green" if success else "red"
    console.print(
        f"[bold {status_color}]{status_icon}[/bold {status_color}] "
        f"Iteration {iteration} ({mode}): "
        f"{'[green]Passed[/green]' if success else '[red]Failed[/red]'}"
    )


def print_final_summary(pipeline_result: Any) -> None:
    if pipeline_result.final_success:
        print_panel(
            f"✓ Successfully generated Verilog code!\n\n"
            f"Total iterations: {len(pipeline_result.iterations)}\n"
            f"Total time: {pipeline_result.total_time:.2f}s",
            title="Success",
            style="green",
        )
    else:
        error_msg = pipeline_result.error_summary or "Unknown error"
        print_panel(
            f"✗ Failed to generate valid Verilog code\n\n"
            f"Total iterations: {len(pipeline_result.iterations)}\n"
            f"Error: {error_msg}",
            title="Failed",
            style="red",
        )


def create_progress() -> Progress:
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    )


def print_banner() -> None:
    banner = Text()
    banner.append("PromptHDL", style="bold cyan")
    banner.append(" - Natural Language to Verilog Generator\n", style="dim")
    console.print(banner)
