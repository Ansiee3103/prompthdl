import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

import click

from prompthdl.cli.output import (
    console,
    print_banner,
    print_error,
    print_info,
    print_success,
    print_warning,
)
from prompthdl.core.config import load_config, validate_dependencies
from prompthdl.simulation.gtkwave import GTKWave
from prompthdl.utils.logger import get_logger

logger = get_logger(__name__)


@click.group(invoke_without_command=True, context_settings=dict(ignore_unknown_options=True, allow_interspersed_args=True))
@click.pass_context
@click.argument("prompt", required=False)
@click.option(
    "--input",
    "-i",
    "input_file",
    type=click.Path(exists=True, path_type=Path),
    help="Input file containing the prompt",
)
@click.option(
    "--output",
    "-o",
    "output_dir",
    type=str,
    default=None,
    help="Output directory for generated files",
)
@click.option(
    "--config",
    "-c",
    "config_file",
    type=click.Path(exists=True),
    help="Configuration file path",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Enable verbose logging",
)
@click.option(
    "--openai-key",
    type=str,
    default=None,
    help="OpenAI API key for online refinement",
)
@click.option(
    "--allow-online",
    is_flag=True,
    help="Allow online LLM usage for refinement",
)
@click.option(
    "--show-waveform",
    is_flag=True,
    help="Automatically open GTKWave after simulation",
)
@click.option(
    "--max-iterations",
    type=int,
    default=None,
    help="Maximum refinement iterations (1-10)",
)
@click.option(
    "--timeout",
    type=int,
    default=None,
    help="Simulation timeout in seconds (10-600)",
)
@click.option(
    "--offline-model",
    type=str,
    default=None,
    help="Offline Ollama model name (default: codellama:7b)",
)
@click.option(
    "--online-model",
    type=str,
    default=None,
    help="Online OpenAI model name (default: gpt-4)",
)
@click.version_option(version="0.1.0", prog_name="prompthdl")
def main(
    ctx: click.Context,
    prompt: Optional[str],
    input_file: Optional[Path],
    output_dir: Optional[str],
    config_file: Optional[str],
    verbose: bool,
    openai_key: Optional[str],
    allow_online: bool,
    show_waveform: bool,
    max_iterations: Optional[int],
    timeout: Optional[int],
    offline_model: Optional[str],
    online_model: Optional[str],
) -> None:
    """
    PromptHDL - Generate Verilog HDL from natural language descriptions.

    PROMPT: Natural language description of the hardware module to generate.

    \b
    Examples:
        prompthdl "Create a 4-bit counter with synchronous reset"
        prompthdl --input requirements.txt --output ./designs
        prompthdl --verbose "Create an 8-bit ALU" --allow-online
        prompthdl check-deps

    \b
    For more information, visit: https://github.com/yourusername/prompthdl
    """
    if ctx.invoked_subcommand is not None:
        return

    print_banner()

    if not prompt and not input_file:
        print_error("Either PROMPT or --input file must be provided")
        console.print("\nUse [cyan]prompthdl --help[/cyan] for usage information")
        sys.exit(1)

    if input_file:
        prompt = input_file.read_text(encoding="utf-8").strip()
        print_info(f"Loaded prompt from: {input_file}")

    cli_overrides = {
        "output_dir": output_dir,
        "verbose": verbose,
        "openai_api_key": openai_key,
        "allow_online": allow_online,
        "auto_open_waveform": show_waveform,
        "max_iterations": max_iterations,
        "simulation_timeout": timeout,
        "offline_model": offline_model,
        "online_model": online_model,
    }

    try:
        config = load_config(config_file, cli_overrides)
    except Exception as e:
        print_error(f"Configuration error: {str(e)}")
        sys.exit(1)

    missing_deps = validate_dependencies(config)
    if missing_deps:
        print_warning("Missing dependencies:")
        for dep in missing_deps:
            console.print(f"  • {dep}")
        if "iverilog" in str(missing_deps) or "vvp" in str(missing_deps):
            print_error("Critical dependencies missing. Cannot proceed.")
            console.print("\nInstall Icarus Verilog: [cyan]https://iverilog.icarus.com/[/cyan]")
            sys.exit(1)

    if config.allow_online and not config.openai_api_key:
        print_warning("Online mode enabled but no OpenAI API key provided")
        print_info("Will only use offline model")

    print_info("Configuration loaded")
    print_info(f"Offline model: {config.offline_model}")
    print_info(f"Output directory: {config.output_dir}")
    print_info(f"Max iterations: {config.max_iterations}")

    try:
        from prompthdl.core.orchestrator import run_pipeline

        result = run_pipeline(prompt, config)

        if result.final_success:
            print_success("Verilog generation completed successfully!")
            if result.final_code and result.final_code.design_file:
                print_info(f"Design file: {result.final_code.design_file}")
                print_info(f"Testbench file: {result.final_code.testbench_file}")
                
                # Automatically open Verilog files in default editor
                try:
                    design_path = Path(result.final_code.design_file).absolute()
                    tb_path = Path(result.final_code.testbench_file).absolute()
                    
                    if os.name == 'nt': # Windows
                        os.startfile(design_path)
                        os.startfile(tb_path)
                    elif sys.platform == 'darwin': # macOS
                        subprocess.Popen(['open', str(design_path)])
                        subprocess.Popen(['open', str(tb_path)])
                    else: # Linux
                        subprocess.Popen(['xdg-open', str(design_path)])
                        subprocess.Popen(['xdg-open', str(tb_path)])
                    print_info("Opened Verilog source files in default editor")
                except Exception as e:
                    logger.debug(f"Could not open Verilog files: {e}")

            if result.final_verification and result.final_verification.simulation:
                sim = result.final_verification.simulation
                if sim.vcd_file:
                    vcd_path = Path(sim.vcd_file).absolute()
                    print_info(f"Waveform file: {vcd_path}")
                    
                    # Automatically open GTKWave if requested or config enabled
                    if config.auto_open_waveform:
                        try:
                            GTKWave.open_vcd(vcd_path)
                            print_info("Launched GTKWave for waveform visualization")
                        except Exception as e:
                            print_warning(f"Could not launch GTKWave: {e}")
        else:
            print_error("Failed to generate valid Verilog code")
            if result.error_summary:
                console.print(f"\n[red]{result.error_summary}[/red]")
            sys.exit(1)

    except ImportError:
        print_warning("Orchestrator not yet implemented")
        print_info(f"Prompt received: {prompt[:100]}...")
        print_success("CLI framework is working!")
    except KeyboardInterrupt:
        print_warning("\nOperation cancelled by user")
        sys.exit(130)
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
        if verbose:
            import traceback

            console.print(traceback.format_exc())
        sys.exit(1)


@main.command("check-deps")
def check_deps() -> None:
    """
    Check if all required dependencies are installed.

    Verifies that Icarus Verilog (iverilog, vvp) and optional
    tools (GTKWave, Ollama) are available on your system.
    """
    import shutil

    console.print("\n[bold cyan]Checking PromptHDL Dependencies[/bold cyan]\n")

    all_good = True

    console.print("[bold]Required Dependencies:[/bold]")

    if shutil.which("iverilog"):
        print_success("iverilog (Icarus Verilog compiler)")
        try:
            import subprocess

            result = subprocess.run(["iverilog", "-V"], capture_output=True, text=True)
            version_line = result.stdout.split("\n")[0] if result.stdout else "Unknown version"
            console.print(f"  [dim]{version_line}[/dim]")
        except Exception:
            pass
    else:
        print_error("iverilog (Icarus Verilog compiler) - NOT FOUND")
        console.print("  [yellow]Install from: https://iverilog.icarus.com/[/yellow]")
        all_good = False

    if shutil.which("vvp"):
        print_success("vvp (Icarus Verilog runtime)")
    else:
        print_error("vvp (Icarus Verilog runtime) - NOT FOUND")
        console.print("  [yellow]Install from: https://iverilog.icarus.com/[/yellow]")
        all_good = False

    console.print("\n[bold]Optional Dependencies:[/bold]")

    if shutil.which("gtkwave"):
        print_success("gtkwave (waveform viewer)")
    else:
        print_warning("gtkwave (waveform viewer) - NOT FOUND")
        console.print("  [dim]Optional: Install for waveform visualization[/dim]")

    try:
        import ollama

        print_success("ollama-python library")

        try:
            client = ollama.Client()
            models = client.list()
            console.print(f"  [dim]Found {len(models.get('models', []))} Ollama model(s)[/dim]")

            has_deepseek = any(
                "deepseek" in m.get("name", "").lower() for m in models.get("models", [])
            )
            if has_deepseek:
                print_success("  codellama:7b model available")
            else:
                print_warning("  codellama:7b model not found")
                console.print("    [dim]Run: ollama pull codellama:7b[/dim]")
        except Exception:
            print_warning("  Ollama server not running")
            console.print("    [dim]Start with: ollama serve[/dim]")
    except ImportError:
        print_warning("ollama-python library - NOT FOUND")
        console.print("  [dim]Install with: pip install ollama[/dim]")

    try:
        import importlib.util

        if importlib.util.find_spec("openai") is not None:
            print_success("openai library (for online refinement)")
        else:
            print_warning("openai library - NOT FOUND")
            console.print("  [dim]Install with: pip install openai[/dim]")
    except ImportError:
        print_warning("openai library - NOT FOUND")
        console.print("  [dim]Install with: pip install openai[/dim]")

    console.print()
    if all_good:
        print_success("All required dependencies are installed!")
        console.print("\n[green]You're ready to use PromptHDL![/green]")
    else:
        print_error("Some required dependencies are missing")
        console.print("\n[yellow]Please install missing dependencies to use PromptHDL[/yellow]")
        sys.exit(1)


if __name__ == "__main__":
    main()
