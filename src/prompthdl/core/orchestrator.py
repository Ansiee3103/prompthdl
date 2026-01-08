import time
from pathlib import Path
from typing import Optional

from ..llm.code_writer import CodeWriter
from ..llm.strategy import LLMManager
from ..simulation.verifier import Verifier
from ..utils.errors import CompilationError, LLMError, SimulationError
from ..utils.logger import get_logger
from ..verilog.compiler import VerilogCompiler
from ..verilog.simulator import VerilogSimulator
from .models import (
    CodeArtifact,
    ErrorType,
    IterationState,
    LLMMode,
    PipelineResult,
    RequirementSpec,
    VerificationResult,
)

logger = get_logger(__name__)


class Orchestrator:
    def __init__(
        self,
        llm_manager: LLMManager,
        output_dir: Path,
        compiler: Optional[VerilogCompiler] = None,
        simulator: Optional[VerilogSimulator] = None,
        verifier: Optional[Verifier] = None,
    ):
        self.llm_manager = llm_manager
        self.output_dir = output_dir
        self.compiler = compiler or VerilogCompiler()
        self.simulator = simulator or VerilogSimulator()
        self.verifier = verifier or Verifier()

        self.output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Initialized Orchestrator with output_dir={output_dir}")

    def run(self, requirement_spec: RequirementSpec) -> PipelineResult:
        logger.info(f"Starting pipeline for module: {requirement_spec.module_name}")

        start_time = time.time()
        iterations: list[IterationState] = []
        final_code: Optional[CodeArtifact] = None
        final_verification: Optional[VerificationResult] = None
        final_success = False
        error_summary: Optional[str] = None

        iteration = 0
        previous_code: Optional[CodeArtifact] = None
        error_feedback: Optional[str] = None

        while self.llm_manager.can_retry():
            iteration += 1
            logger.info(f"\n{'='*60}\nIteration {iteration}\n{'='*60}")

            try:
                iteration_state = self._run_iteration(
                    requirement_spec,
                    iteration,
                    previous_code,
                    error_feedback,
                )

                iterations.append(iteration_state)

                if iteration_state.success:
                    logger.info(f"✓ Iteration {iteration} succeeded! Pipeline complete.")
                    final_code = iteration_state.code_artifact
                    final_verification = iteration_state.verification_result
                    final_success = True
                    break
                else:
                    logger.warning(f"✗ Iteration {iteration} failed. Preparing for refinement...")
                    previous_code = iteration_state.code_artifact
                    error_feedback = self._build_error_feedback(iteration_state.verification_result)

            except (LLMError, CompilationError, SimulationError) as e:
                logger.error(f"Iteration {iteration} failed with error: {e}")

                iteration_state = IterationState(
                    iteration=iteration,
                    requirement_spec=requirement_spec,
                    llm_mode=LLMMode.OFFLINE,
                    success=False,
                )
                iterations.append(iteration_state)

                error_feedback = str(e)

            except Exception as e:
                logger.error(f"Unexpected error in iteration {iteration}: {e}")
                error_summary = f"Unexpected error: {str(e)}"
                break

        if not final_success and iterations:
            last_iteration = iterations[-1]
            if last_iteration.verification_result:
                error_summary = self._build_error_summary(last_iteration.verification_result)
            else:
                error_summary = "Pipeline failed to generate valid code"

        total_time = time.time() - start_time

        result = PipelineResult(
            final_success=final_success,
            requirement_spec=requirement_spec,
            iterations=iterations,
            final_code=final_code,
            final_verification=final_verification,
            total_time=total_time,
            error_summary=error_summary,
        )

        logger.info(
            f"\nPipeline completed in {total_time:.2f}s "
            f"after {len(iterations)} iteration(s). "
            f"Success: {final_success}"
        )

        if final_success:
            stats = self.llm_manager.get_statistics()
            logger.info(f"LLM Statistics: {stats}")

        return result

    def _run_iteration(
        self,
        requirement_spec: RequirementSpec,
        iteration: int,
        previous_code: Optional[CodeArtifact],
        error_feedback: Optional[str],
    ) -> IterationState:
        logger.info(f"Step 1: {'Refining' if previous_code else 'Generating'} code...")

        if previous_code and error_feedback:
            code_artifact = self.llm_manager.refine_code(
                requirement_spec,
                previous_code,
                error_feedback,
            )
        else:
            code_artifact = self.llm_manager.generate_code(requirement_spec)

        logger.info(
            f"Code generated using {code_artifact.llm_mode.value} LLM "
            f"in {code_artifact.generation_time:.2f}s"
        )

        logger.info("Step 2: Saving code files...")
        code_artifact = CodeWriter.save_code_files(
            code_artifact,
            requirement_spec,
            self.output_dir,
        )

        logger.info("Step 3: Compiling Verilog code...")
        compilation_result = self.compiler.compile(
            design_file=code_artifact.design_file,
            testbench_file=code_artifact.testbench_file,
            output_file=self.output_dir / f"{requirement_spec.module_name}.vvp",
        )

        if compilation_result.success:
            logger.info(f"✓ Compilation succeeded in {compilation_result.compilation_time:.2f}s")
        else:
            logger.warning(f"✗ Compilation failed with {len(compilation_result.errors)} error(s)")

        simulation_result = None
        if compilation_result.success:
            logger.info("Step 4: Running simulation...")
            try:
                simulation_result = self.simulator.simulate(
                    compiled_file=compilation_result.output_file,
                )

                if simulation_result.success:
                    logger.info(
                        f"✓ Simulation succeeded in {simulation_result.simulation_time:.2f}s"
                    )
                    if simulation_result.vcd_file:
                        logger.info(f"VCD file: {simulation_result.vcd_file}")
                else:
                    logger.warning("✗ Simulation failed")

            except Exception as e:
                logger.error(f"Simulation error: {e}")
                simulation_result = None

        logger.info("Step 5: Verifying results...")
        verification_result = self.verifier.verify(
            compilation=compilation_result,
            simulation=simulation_result,
        )

        success = verification_result.passed

        iteration_state = IterationState(
            iteration=iteration,
            requirement_spec=requirement_spec,
            code_artifact=code_artifact,
            verification_result=verification_result,
            llm_mode=code_artifact.llm_mode,
            refinement_prompt=error_feedback,
            success=success,
        )

        return iteration_state

    def _build_error_feedback(self, verification_result: Optional[VerificationResult]) -> str:
        if not verification_result:
            return "Unknown error occurred during verification"

        feedback_parts = []

        priority_level = self._get_error_priority(verification_result.error_type)
        feedback_parts.append(
            f"Error Priority: {priority_level} - {verification_result.error_type.value.upper() if verification_result.error_type else 'UNKNOWN'}"
        )

        if verification_result.compilation and not verification_result.compilation.success:
            feedback_parts.append("\n[COMPILATION ERRORS]")
            if verification_result.error_messages:
                feedback_parts.append("Specific Errors:")
                for i, error in enumerate(verification_result.error_messages[:5], 1):
                    feedback_parts.append(f"  {i}. {error}")

            if verification_result.compilation.stderr:
                feedback_parts.append("\nCompiler Output (first 500 chars):")
                feedback_parts.append(verification_result.compilation.stderr[:500])

        if verification_result.simulation and not verification_result.simulation.success:
            feedback_parts.append("\n[SIMULATION ERRORS]")
            if verification_result.simulation.timeout:
                feedback_parts.append(
                    "  - Simulation timed out (possible infinite loop or missing $finish)"
                )

            if verification_result.simulation.stderr:
                feedback_parts.append("\nSimulation Output (first 500 chars):")
                feedback_parts.append(verification_result.simulation.stderr[:500])

        if verification_result.suggestions:
            feedback_parts.append("\n[RECOMMENDED FIXES]")
            for i, suggestion in enumerate(verification_result.suggestions[:5], 1):
                feedback_parts.append(f"  {i}. {suggestion}")

        if verification_result.passed is False:
            feedback_parts.append("\n[ACTION REQUIRED]")
            feedback_parts.append(
                "Generate corrected code that addresses the above issues. "
                "Focus on the highest priority errors first."
            )

        return "\n".join(feedback_parts)

    def _get_error_priority(self, error_type: Optional[ErrorType]) -> str:
        if not error_type:
            return "UNKNOWN"

        priority_map = {
            ErrorType.SYNTAX: "CRITICAL",
            ErrorType.COMPILATION: "CRITICAL",
            ErrorType.LOGIC: "HIGH",
            ErrorType.TIMING: "MEDIUM",
            ErrorType.INCOMPLETE: "MEDIUM",
            ErrorType.UNKNOWN: "UNKNOWN",
        }

        return priority_map.get(error_type, "UNKNOWN")

    def _build_error_summary(self, verification_result: VerificationResult) -> str:
        summary_parts = []

        if verification_result.error_type:
            summary_parts.append(f"Final error type: {verification_result.error_type.value}")

        if verification_result.error_messages:
            error_count = len(verification_result.error_messages)
            summary_parts.append(f"Total errors: {error_count}")
            summary_parts.append("Key errors:")
            for error in verification_result.error_messages[:3]:
                summary_parts.append(f"  - {error}")

        return "\n".join(summary_parts)


def run_pipeline(prompt: str, config) -> PipelineResult:
    """
    Main entry point for running the full pipeline.

    Args:
        prompt: Natural language description of hardware module
        config: PromptHDLConfig instance

    Returns:
        PipelineResult with final success status and artifacts
    """
    from ..cli.output import (
        console,
        create_progress,
        print_final_summary,
        print_header,
        print_info,
        print_iteration_summary,
        print_signal_analysis,
        print_success,
        print_verification_table,
    )
    from ..llm.strategy import LLMManager
    from ..parser.nlp_parser import NLPParser

    logger.info("Starting PromptHDL pipeline")

    print_header("Phase 1: Parsing Requirements")
    with create_progress() as progress:
        task = progress.add_task("Analyzing prompt...", total=None)
        parser = NLPParser()
        requirement_spec = parser.parse(prompt)
        progress.update(task, completed=True)

    print_success(f"Module: {requirement_spec.module_name}")
    print_info(f"Complexity: {requirement_spec.complexity.value}")
    if requirement_spec.ports:
        print_info(f"Ports: {len(requirement_spec.ports)} detected")

    print_header("Phase 2: Setting Up LLM Manager")
    from ..llm.offline import OfflineLLM
    from ..llm.online import OnlineLLM
    from ..llm.strategy import RetryStrategy
    
    # Create offline LLM
    offline_llm = OfflineLLM(config=config)
    
    # Create online LLM if enabled
    online_llm = None
    if config.allow_online and config.openai_api_key:
        online_llm = OnlineLLM(config=config, user_consent=True)
    
    # Create retry strategy
    strategy = RetryStrategy(
        max_iterations=config.max_iterations,
        max_offline_attempts=config.max_iterations - 1,
        allow_online=config.allow_online and bool(config.openai_api_key),
    )
    
    # Create LLM manager
    llm_manager = LLMManager(
        offline_llm=offline_llm,
        online_llm=online_llm,
        strategy=strategy,
    )
    
    print_info(f"Offline model: {config.offline_model}")
    if config.allow_online and config.openai_api_key:
        print_info(f"Online model: {config.online_model} (fallback enabled)")

    print_header("Phase 3: Running Iterative Pipeline")
    output_dir = config.ensure_output_dir()
    orchestrator = Orchestrator(
        llm_manager=llm_manager,
        output_dir=output_dir,
    )

    result = orchestrator.run(requirement_spec)

    print_header("Phase 4: Results")

    for iteration_state in result.iterations:
        print_iteration_summary(
            iteration_state.iteration,
            iteration_state.success,
            iteration_state.llm_mode.value,
        )

        if config.verbose and iteration_state.verification_result:
            console.print()
            print_verification_table(iteration_state.verification_result)

            if (
                iteration_state.verification_result.signal_analyses
                and len(iteration_state.verification_result.signal_analyses) > 0
            ):
                print_signal_analysis(iteration_state.verification_result.signal_analyses)

    console.print()
    print_final_summary(result)

    if result.final_success:
        stats = llm_manager.get_statistics()
        console.print(
            f"\n[dim]Total attempts: {stats['total_attempts']} "
            f"(offline: {stats['offline_attempts']}, "
            f"online: {stats['online_attempts']})[/dim]"
        )

    return result
