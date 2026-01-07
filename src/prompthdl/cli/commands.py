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


@click.command()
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
    help="Offline Ollama model name",
)
@click.option(
    "--online-model",
    type=str,
    default=None,
    help="Online OpenAI model name",
)
@click.version_option(version="0.1.0", prog_name="prompthdl")
def main(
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
    """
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
            console.print(
                "\nInstall Icarus Verilog: [cyan]https://iverilog.icarus.com/[/cyan]"
            )
            sys.exit(1)

    if config.allow_online and not config.openai_api_key:
        print_warning("Online mode enabled but no OpenAI API key provided")
        print_info("Will only use offline model")

    print_info(f"Configuration loaded")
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
            if result.final_verification and result.final_verification.simulation:
                sim = result.final_verification.simulation
                if sim.vcd_file:
                    print_info(f"Waveform file: {sim.vcd_file}")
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


if __name__ == "__main__":
    main()
