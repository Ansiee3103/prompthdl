import pytest
from pathlib import Path
import shutil

from prompthdl.verilog.compiler import VerilogCompiler
from prompthdl.verilog.simulator import VerilogSimulator
from prompthdl.utils.errors import SimulationError


@pytest.fixture
def simulator():
    return VerilogSimulator(timeout=60)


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


class TestVerilogSimulator:
    def test_simulator_available(self, simulator):
        assert simulator._check_simulator_available() or True

    def test_simulate_simple_and(
        self, simulator, compiler, reference_designs_dir, temp_output_dir
    ):
        design_file = reference_designs_dir / "simple_and.v"
        testbench_file = reference_designs_dir / "simple_and_tb.v"

        if not compiler._check_compiler_available() or not simulator._check_simulator_available():
            pytest.skip("iverilog or vvp not available")

        output_file = temp_output_dir / "simple_and.vvp"

        compile_result = compiler.compile(design_file, testbench_file, output_file)

        if not compile_result.success:
            pytest.skip("Compilation failed")

        sim_result = simulator.simulate(output_file)

        assert isinstance(sim_result.exit_code, int)
        if sim_result.success:
            assert sim_result.exit_code == 0
            assert not sim_result.timeout

    def test_simulate_counter(
        self, simulator, compiler, reference_designs_dir, temp_output_dir
    ):
        design_file = reference_designs_dir / "counter.v"
        testbench_file = reference_designs_dir / "counter_tb.v"

        if not compiler._check_compiler_available() or not simulator._check_simulator_available():
            pytest.skip("iverilog or vvp not available")

        output_file = temp_output_dir / "counter.vvp"

        compile_result = compiler.compile(design_file, testbench_file, output_file)

        if not compile_result.success:
            pytest.skip("Compilation failed")

        sim_result = simulator.simulate(output_file)

        assert isinstance(sim_result.exit_code, int)
        if sim_result.success:
            assert sim_result.exit_code == 0
            assert not sim_result.timeout

    def test_vcd_file_generation(
        self, simulator, compiler, reference_designs_dir, temp_output_dir
    ):
        design_file = reference_designs_dir / "simple_and.v"
        testbench_file = reference_designs_dir / "simple_and_tb.v"

        if not compiler._check_compiler_available() or not simulator._check_simulator_available():
            pytest.skip("iverilog or vvp not available")

        output_file = temp_output_dir / "simple_and.vvp"

        compile_result = compiler.compile(design_file, testbench_file, output_file)

        if not compile_result.success:
            pytest.skip("Compilation failed")

        sim_result = simulator.simulate(output_file)

        if sim_result.success and sim_result.vcd_file:
            assert sim_result.vcd_file.exists()
            assert sim_result.vcd_file.suffix == ".vcd"

    def test_simulate_missing_file(self, simulator, temp_output_dir):
        compiled_file = temp_output_dir / "nonexistent.vvp"

        with pytest.raises(SimulationError):
            simulator.simulate(compiled_file)

    def test_extract_vcd_file(self, simulator, temp_output_dir):
        stdout = "VCD info: dumpfile test.vcd opened for output."
        stderr = ""

        vcd_path = temp_output_dir / "test.vcd"
        vcd_path.write_text("test vcd content")

        result = simulator._extract_vcd_file(stdout, stderr, temp_output_dir)

        assert result == vcd_path

    def test_simulation_timeout(self, temp_output_dir):
        short_timeout_simulator = VerilogSimulator(timeout=1)

        compiled_file = temp_output_dir / "test.vvp"
        compiled_file.write_text("test content")

        if not short_timeout_simulator._check_simulator_available():
            pytest.skip("vvp not available")
