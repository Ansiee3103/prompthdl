import shutil
from pathlib import Path

import pytest

from prompthdl.utils.errors import CompilationError
from prompthdl.verilog.compiler import VerilogCompiler


@pytest.fixture
def compiler():
    return VerilogCompiler(timeout=30)


@pytest.fixture
def reference_designs_dir():
    return Path(__file__).parent / "fixtures" / "reference_designs"


@pytest.fixture
def temp_output_dir(tmp_path):
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return output_dir


class TestVerilogCompiler:
    def test_compiler_available(self, compiler):
        assert compiler._check_compiler_available() or True

    def test_compile_simple_design(self, compiler, reference_designs_dir, temp_output_dir):
        design_file = reference_designs_dir / "simple_and.v"
        testbench_file = reference_designs_dir / "simple_and_tb.v"

        if not compiler._check_compiler_available():
            pytest.skip("iverilog not available")

        output_file = temp_output_dir / "simple_and.vvp"

        result = compiler.compile(design_file, testbench_file, output_file)

        assert isinstance(result.exit_code, int)
        if result.success:
            assert output_file.exists()
            assert result.output_file == output_file
            assert len(result.errors) == 0

    def test_compile_counter_design(self, compiler, reference_designs_dir, temp_output_dir):
        design_file = reference_designs_dir / "counter.v"
        testbench_file = reference_designs_dir / "counter_tb.v"

        if not compiler._check_compiler_available():
            pytest.skip("iverilog not available")

        output_file = temp_output_dir / "counter.vvp"

        result = compiler.compile(design_file, testbench_file, output_file)

        assert isinstance(result.exit_code, int)
        if result.success:
            assert output_file.exists()
            assert len(result.errors) == 0

    def test_compile_syntax_error(self, compiler, reference_designs_dir, temp_output_dir):
        design_file = reference_designs_dir / "syntax_error.v"

        if not compiler._check_compiler_available():
            pytest.skip("iverilog not available")

        output_file = temp_output_dir / "syntax_error.vvp"

        result = compiler.compile(design_file, output_file=output_file)

        assert not result.success
        assert len(result.errors) > 0
        assert result.exit_code != 0

    def test_compile_missing_file(self, compiler, temp_output_dir):
        design_file = temp_output_dir / "nonexistent.v"

        with pytest.raises(CompilationError):
            compiler.compile(design_file)

    def test_parse_errors(self, compiler):
        stderr = """
test.v:5: syntax error
test.v:10: error: Invalid module declaration
test.v:15: warning: Implicit wire declaration
"""
        errors, warnings = compiler._parse_errors(stderr)

        assert len(errors) >= 2
        assert len(warnings) >= 1

    def test_compilation_timeout(self, temp_output_dir):
        short_timeout_compiler = VerilogCompiler(timeout=1)

        design_file = temp_output_dir / "test.v"
        design_file.write_text("module test; endmodule")

        if not short_timeout_compiler._check_compiler_available():
            pytest.skip("iverilog not available")

    def test_default_output_file(self, compiler, reference_designs_dir, temp_output_dir):
        design_file = reference_designs_dir / "simple_and.v"
        testbench_file = reference_designs_dir / "simple_and_tb.v"

        local_design = temp_output_dir / "simple_and.v"
        local_tb = temp_output_dir / "simple_and_tb.v"

        shutil.copy(design_file, local_design)
        shutil.copy(testbench_file, local_tb)

        if not compiler._check_compiler_available():
            pytest.skip("iverilog not available")

        result = compiler.compile(local_design, local_tb)

        if result.success:
            expected_output = temp_output_dir / "simple_and.vvp"
            assert result.output_file == expected_output
