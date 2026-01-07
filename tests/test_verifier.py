from pathlib import Path

import pytest

from prompthdl.core.models import CompilationResult, ErrorType, SimulationResult
from prompthdl.simulation.vcd_parser import VCDParser
from prompthdl.simulation.verifier import Verifier


@pytest.fixture
def simple_vcd_file(tmp_path):
    vcd_content = """$date
    Tue Jan  7 11:00:00 2026
$end
$version
    Icarus Verilog
$end
$timescale
    1ns
$end
$scope module counter_tb $end
$var wire 4 ! count [3:0] $end
$var reg 1 " clk $end
$var reg 1 # rst $end
$upscope $end
$enddefinitions $end
$dumpvars
b0000 !
0"
1#
$end
#0
#5
1"
#10
0"
0#
#15
1"
b0001 !
#20
0"
#25
1"
b0010 !
#30
0"
#35
1"
b0011 !
#40
0"
"""
    vcd_file = tmp_path / "test.vcd"
    vcd_file.write_text(vcd_content)
    return vcd_file


@pytest.fixture
def successful_compilation():
    return CompilationResult(
        success=True,
        output_file=Path("test.vvp"),
        stdout="",
        stderr="",
        errors=[],
        warnings=[],
        exit_code=0,
        compilation_time=0.1,
    )


@pytest.fixture
def failed_compilation():
    return CompilationResult(
        success=False,
        output_file=None,
        stdout="",
        stderr="syntax error",
        errors=["test.v:10: syntax error", "test.v:10: error: missing semicolon"],
        warnings=[],
        exit_code=1,
        compilation_time=0.1,
    )


@pytest.fixture
def successful_simulation(simple_vcd_file):
    return SimulationResult(
        success=True,
        vcd_file=simple_vcd_file,
        stdout="PASS: Counter reached expected value\n$finish at time 210",
        stderr="",
        exit_code=0,
        simulation_time=0.2,
        timeout=False,
    )


@pytest.fixture
def failed_simulation():
    return SimulationResult(
        success=False,
        vcd_file=None,
        stdout="",
        stderr="Error: Module instantiation failed",
        exit_code=1,
        simulation_time=0.1,
        timeout=False,
    )


@pytest.fixture
def timeout_simulation():
    return SimulationResult(
        success=False,
        vcd_file=None,
        stdout="",
        stderr="",
        exit_code=-1,
        simulation_time=60.0,
        timeout=True,
    )


class TestVCDParser:
    def test_parse_vcd_file(self, simple_vcd_file):
        parser = VCDParser(simple_vcd_file)
        signals = parser.get_signals()
        assert len(signals) > 0
        assert any("count" in s for s in signals)

    def test_get_signal_values(self, simple_vcd_file):
        parser = VCDParser(simple_vcd_file)
        signals = parser.get_signals()
        if signals:
            values = parser.get_signal_values(signals[0])
            assert isinstance(values, list)

    def test_analyze_signal(self, simple_vcd_file):
        parser = VCDParser(simple_vcd_file)
        signals = parser.get_signals()
        if signals:
            analysis = parser.analyze_signal(signals[0])
            assert analysis.signal_name == signals[0]
            assert isinstance(analysis.transitions, int)

    def test_nonexistent_vcd_file(self):
        with pytest.raises(Exception):
            VCDParser(Path("nonexistent.vcd"))

    def test_get_time_range(self, simple_vcd_file):
        parser = VCDParser(simple_vcd_file)
        start, end = parser.get_time_range()
        assert start == 0
        assert end >= 0


class TestVerifier:
    def test_verify_compilation_failure(self, failed_compilation):
        verifier = Verifier()
        result = verifier.verify(failed_compilation, None)

        assert result.passed is False
        assert result.error_type == ErrorType.SYNTAX
        assert len(result.error_messages) > 0
        assert len(result.suggestions) > 0

    def test_verify_simulation_failure(self, successful_compilation, failed_simulation):
        verifier = Verifier()
        result = verifier.verify(successful_compilation, failed_simulation)

        assert result.passed is False
        assert result.error_type == ErrorType.LOGIC
        assert len(result.error_messages) > 0

    def test_verify_timeout(self, successful_compilation, timeout_simulation):
        verifier = Verifier()
        result = verifier.verify(successful_compilation, timeout_simulation)

        assert result.passed is False
        assert result.error_type == ErrorType.TIMING
        assert any("timeout" in msg.lower() for msg in result.error_messages)

    def test_verify_successful_simulation(self, successful_compilation, successful_simulation):
        verifier = Verifier()
        result = verifier.verify(successful_compilation, successful_simulation)

        assert result.compilation is not None
        assert result.simulation is not None
        assert result.assertions_passed >= 0

    def test_extract_assertions_pass(self):
        verifier = Verifier()
        stdout = "PASS: Test 1\nPASS: Test 2\n"
        passed, failed = verifier._extract_assertions(stdout)
        assert passed >= 2
        assert failed == 0

    def test_extract_assertions_fail(self):
        verifier = Verifier()
        stdout = "FAIL: Test 1\nERROR: Test 2\n"
        passed, failed = verifier._extract_assertions(stdout)
        assert failed >= 2

    def test_classify_compilation_errors_syntax(self):
        verifier = Verifier()
        errors = ["syntax error at line 10", "unexpected token ';'"]
        error_type = verifier._classify_compilation_errors(errors)
        assert error_type == ErrorType.SYNTAX

    def test_classify_compilation_errors_incomplete(self):
        verifier = Verifier()
        errors = ["signal 'x' is not declared", "undefined reference to 'module'"]
        error_type = verifier._classify_compilation_errors(errors)
        assert error_type == ErrorType.INCOMPLETE

    def test_generate_error_feedback(self, failed_compilation):
        verifier = Verifier()
        result = verifier.verify(failed_compilation, None)
        feedback = verifier.generate_error_feedback(result)

        assert isinstance(feedback, str)
        assert len(feedback) > 0
        assert "Error Type" in feedback or "error" in feedback.lower()

    def test_generate_compilation_suggestions_syntax(self):
        verifier = Verifier()
        suggestions = verifier._generate_compilation_suggestions(
            ["syntax error"], ErrorType.SYNTAX
        )
        assert len(suggestions) > 0
        assert any("semicolon" in s.lower() for s in suggestions)

    def test_generate_compilation_suggestions_incomplete(self):
        verifier = Verifier()
        suggestions = verifier._generate_compilation_suggestions(
            ["undeclared"], ErrorType.INCOMPLETE
        )
        assert len(suggestions) > 0
        assert any("declare" in s.lower() for s in suggestions)
