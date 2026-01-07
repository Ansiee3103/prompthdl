import re
from pathlib import Path
from typing import Optional

from prompthdl.core.models import (
    CompilationResult,
    ErrorType,
    SimulationResult,
    SignalAnalysis,
    VerificationResult,
)
from prompthdl.simulation.vcd_parser import VCDParser
from prompthdl.utils.logger import get_logger

logger = get_logger(__name__)


class Verifier:
    def __init__(self):
        self.vcd_parser: Optional[VCDParser] = None

    def verify(
        self,
        compilation: Optional[CompilationResult],
        simulation: Optional[SimulationResult],
    ) -> VerificationResult:
        if not compilation or not compilation.success:
            return self._handle_compilation_failure(compilation)

        if not simulation or not simulation.success:
            return self._handle_simulation_failure(compilation, simulation)

        return self._handle_successful_simulation(compilation, simulation)

    def _handle_compilation_failure(
        self, compilation: Optional[CompilationResult]
    ) -> VerificationResult:
        error_messages = []
        suggestions = []
        error_type = ErrorType.COMPILATION

        if compilation:
            error_messages = compilation.errors
            error_type = self._classify_compilation_errors(compilation.errors)
            suggestions = self._generate_compilation_suggestions(error_messages, error_type)

        return VerificationResult(
            passed=False,
            compilation=compilation,
            simulation=None,
            error_type=error_type,
            error_messages=error_messages,
            suggestions=suggestions,
        )

    def _handle_simulation_failure(
        self, compilation: CompilationResult, simulation: Optional[SimulationResult]
    ) -> VerificationResult:
        error_messages = []
        suggestions = []
        error_type = ErrorType.UNKNOWN

        if simulation:
            if simulation.timeout:
                error_type = ErrorType.TIMING
                error_messages = ["Simulation timed out"]
                suggestions = [
                    "Add $finish statement to testbench",
                    "Check for infinite loops in design",
                    "Verify clock generation logic",
                ]
            else:
                error_messages = [simulation.stderr] if simulation.stderr else []
                error_type = ErrorType.LOGIC
                suggestions = ["Check testbench logic", "Verify module instantiation"]

        return VerificationResult(
            passed=False,
            compilation=compilation,
            simulation=simulation,
            error_type=error_type,
            error_messages=error_messages,
            suggestions=suggestions,
        )

    def _handle_successful_simulation(
        self, compilation: CompilationResult, simulation: SimulationResult
    ) -> VerificationResult:
        signal_analyses = []
        assertions_passed = 0
        assertions_failed = 0
        error_messages = []
        suggestions = []

        if simulation.vcd_file and simulation.vcd_file.exists():
            try:
                self.vcd_parser = VCDParser(simulation.vcd_file)
                signal_analyses = self._analyze_all_signals()
            except Exception as e:
                logger.error(f"Failed to analyze VCD file: {e}")
                error_messages.append(f"VCD analysis failed: {e}")

        assertions_passed, assertions_failed = self._extract_assertions(simulation.stdout)

        passed = assertions_failed == 0 and len(error_messages) == 0

        if not passed:
            error_type = ErrorType.LOGIC
            if assertions_failed > 0:
                error_messages.append(f"{assertions_failed} assertion(s) failed")
                suggestions.extend(self._generate_assertion_suggestions(simulation.stdout))
        else:
            error_type = None

        signal_issues = [issue for sa in signal_analyses for issue in sa.issues]
        if signal_issues:
            error_messages.extend(signal_issues[:5])

        return VerificationResult(
            passed=passed,
            compilation=compilation,
            simulation=simulation,
            signal_analyses=signal_analyses,
            assertions_passed=assertions_passed,
            assertions_failed=assertions_failed,
            error_type=error_type,
            error_messages=error_messages,
            suggestions=suggestions,
        )

    def _analyze_all_signals(self) -> list[SignalAnalysis]:
        if not self.vcd_parser:
            return []

        signals = self.vcd_parser.get_signals()
        analyses = []

        for signal in signals[:20]:
            try:
                analysis = self.vcd_parser.analyze_signal(signal)
                analyses.append(analysis)
            except Exception as e:
                logger.warning(f"Failed to analyze signal {signal}: {e}")

        return analyses

    def _extract_assertions(self, stdout: str) -> tuple[int, int]:
        passed = 0
        failed = 0

        pass_patterns = [
            r"PASS",
            r"PASSED",
            r"Test passed",
            r"✓",
            r"SUCCESS",
        ]

        fail_patterns = [
            r"FAIL",
            r"FAILED",
            r"ERROR",
            r"Test failed",
            r"✗",
            r"ASSERTION FAILED",
        ]

        for pattern in pass_patterns:
            passed += len(re.findall(pattern, stdout, re.IGNORECASE))

        for pattern in fail_patterns:
            failed += len(re.findall(pattern, stdout, re.IGNORECASE))

        if passed == 0 and failed == 0:
            if "$finish" in stdout or "$stop" in stdout:
                passed = 1

        return passed, failed

    def _classify_compilation_errors(self, errors: list[str]) -> ErrorType:
        if not errors:
            return ErrorType.UNKNOWN

        error_text = " ".join(errors).lower()

        syntax_keywords = [
            "syntax error",
            "unexpected",
            "parse error",
            "missing",
            "';'",
            "identifier",
        ]
        if any(kw in error_text for kw in syntax_keywords):
            return ErrorType.SYNTAX

        incomplete_keywords = [
            "undeclared",
            "not declared",
            "unknown",
            "undefined",
        ]
        if any(kw in error_text for kw in incomplete_keywords):
            return ErrorType.INCOMPLETE

        return ErrorType.COMPILATION

    def _generate_compilation_suggestions(
        self, errors: list[str], error_type: ErrorType
    ) -> list[str]:
        suggestions = []

        if error_type == ErrorType.SYNTAX:
            suggestions.extend(
                [
                    "Check for missing semicolons",
                    "Verify module declaration syntax",
                    "Ensure all begin-end blocks are properly closed",
                ]
            )
        elif error_type == ErrorType.INCOMPLETE:
            suggestions.extend(
                [
                    "Declare all signals before use",
                    "Ensure all modules are properly defined",
                    "Check port declarations match instantiation",
                ]
            )
        else:
            suggestions.extend(
                [
                    "Review compiler error messages carefully",
                    "Check Verilog syntax reference",
                ]
            )

        return suggestions

    def _generate_assertion_suggestions(self, stdout: str) -> list[str]:
        suggestions = []

        if "assertion" in stdout.lower():
            suggestions.append("Review failed assertions in simulation output")

        if "x" in stdout.lower() or "unknown" in stdout.lower():
            suggestions.append("Initialize all signals to avoid X (unknown) values")

        if "mismatch" in stdout.lower():
            suggestions.append("Verify expected vs actual values in testbench")

        return suggestions

    def classify_error(
        self,
        compilation: Optional[CompilationResult],
        simulation: Optional[SimulationResult],
        verification: VerificationResult,
    ) -> ErrorType:
        if verification.error_type:
            return verification.error_type

        if not compilation or not compilation.success:
            return self._classify_compilation_errors(
                compilation.errors if compilation else []
            )

        if not simulation or not simulation.success:
            if simulation and simulation.timeout:
                return ErrorType.TIMING
            return ErrorType.LOGIC

        return ErrorType.UNKNOWN

    def generate_error_feedback(self, verification: VerificationResult) -> str:
        feedback_parts = []

        if verification.error_type:
            feedback_parts.append(f"Error Type: {verification.error_type.value}")

        if verification.error_messages:
            feedback_parts.append("\nErrors:")
            for msg in verification.error_messages[:5]:
                feedback_parts.append(f"  - {msg}")

        if verification.compilation and not verification.compilation.success:
            feedback_parts.append("\nCompilation failed with:")
            for err in verification.compilation.errors[:3]:
                feedback_parts.append(f"  - {err}")

        if verification.simulation and not verification.simulation.success:
            feedback_parts.append("\nSimulation failed")
            if verification.simulation.stderr:
                feedback_parts.append(f"  Error: {verification.simulation.stderr[:200]}")

        if verification.assertions_failed > 0:
            feedback_parts.append(
                f"\nAssertion failures: {verification.assertions_failed} failed, "
                f"{verification.assertions_passed} passed"
            )

        if verification.suggestions:
            feedback_parts.append("\nSuggestions:")
            for sugg in verification.suggestions[:3]:
                feedback_parts.append(f"  - {sugg}")

        return "\n".join(feedback_parts)
