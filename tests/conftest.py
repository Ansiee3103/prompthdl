import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest

from prompthdl.core.config import PromptHDLConfig
from prompthdl.core.models import (
    CodeArtifact,
    CompilationResult,
    DesignComplexity,
    LLMMode,
    Port,
    PortDirection,
    RequirementSpec,
    SimulationResult,
    VerificationResult,
)


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create temporary directory for tests"""
    with tempfile.TemporaryDirectory(prefix="prompthdl_test_") as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_config(temp_dir: Path) -> PromptHDLConfig:
    """Create test configuration"""
    return PromptHDLConfig(
        offline_model="deepseek-coder",
        online_model="gpt-4",
        ollama_host="http://localhost:11434",
        max_iterations=3,
        simulation_timeout=30,
        output_dir=str(temp_dir / "output"),
        verbose=False,
        auto_open_waveform=False,
        allow_online=False,
    )


@pytest.fixture
def sample_prompt() -> str:
    """Sample natural language prompt"""
    return "Create a 4-bit counter with synchronous reset"


@pytest.fixture
def sample_requirement_spec() -> RequirementSpec:
    """Sample requirement specification"""
    return RequirementSpec(
        prompt="Create a 4-bit counter with synchronous reset",
        module_name="counter_4bit",
        ports=[
            Port(name="clk", direction=PortDirection.INPUT, width=1),
            Port(name="rst", direction=PortDirection.INPUT, width=1),
            Port(name="count", direction=PortDirection.OUTPUT, width=4),
        ],
        functionality="4-bit counter with synchronous reset",
        complexity=DesignComplexity.SIMPLE,
    )


@pytest.fixture
def sample_verilog_design() -> str:
    """Sample Verilog design code"""
    return """module counter_4bit(
    input wire clk,
    input wire rst,
    output reg [3:0] count
);

always @(posedge clk) begin
    if (rst)
        count <= 4'b0000;
    else
        count <= count + 1;
end

endmodule
"""


@pytest.fixture
def sample_verilog_testbench() -> str:
    """Sample Verilog testbench code"""
    return """module counter_4bit_tb;

reg clk;
reg rst;
wire [3:0] count;

counter_4bit uut (
    .clk(clk),
    .rst(rst),
    .count(count)
);

initial begin
    $dumpfile("counter_4bit.vcd");
    $dumpvars(0, counter_4bit_tb);
    
    clk = 0;
    rst = 1;
    #10 rst = 0;
    #100 $finish;
end

always #5 clk = ~clk;

endmodule
"""


@pytest.fixture
def sample_code_artifact(temp_dir: Path) -> CodeArtifact:
    """Sample code artifact"""
    design_file = temp_dir / "counter_4bit.v"
    testbench_file = temp_dir / "counter_4bit_tb.v"

    return CodeArtifact(
        design_code="module counter_4bit(...); endmodule",
        testbench_code="module counter_4bit_tb; endmodule",
        design_file=design_file,
        testbench_file=testbench_file,
        llm_mode=LLMMode.OFFLINE,
        generation_time=2.5,
    )


@pytest.fixture
def sample_compilation_result(temp_dir: Path) -> CompilationResult:
    """Sample successful compilation result"""
    return CompilationResult(
        success=True,
        output_file=temp_dir / "counter_4bit.vvp",
        stdout="",
        stderr="",
        errors=[],
        warnings=[],
        exit_code=0,
        compilation_time=0.5,
    )


@pytest.fixture
def sample_compilation_error() -> CompilationResult:
    """Sample failed compilation result"""
    return CompilationResult(
        success=False,
        output_file=None,
        stdout="",
        stderr="counter_4bit.v:10: syntax error",
        errors=["counter_4bit.v:10: syntax error"],
        warnings=[],
        exit_code=1,
        compilation_time=0.3,
    )


@pytest.fixture
def sample_simulation_result(temp_dir: Path) -> SimulationResult:
    """Sample successful simulation result"""
    return SimulationResult(
        success=True,
        vcd_file=temp_dir / "counter_4bit.vcd",
        stdout="VCD info: dumpfile counter_4bit.vcd opened",
        stderr="",
        exit_code=0,
        simulation_time=0.8,
        timeout=False,
    )


@pytest.fixture
def sample_verification_result() -> VerificationResult:
    """Sample successful verification result"""
    return VerificationResult(
        passed=True,
        assertions_passed=5,
        assertions_failed=0,
        error_type=None,
        error_messages=[],
        suggestions=[],
    )


@pytest.fixture
def sample_prompts() -> list[str]:
    """Collection of sample prompts for testing"""
    return [
        "Create a 4-bit counter with synchronous reset",
        "Design an 8-bit ALU with addition, subtraction, AND, and OR operations",
        "Implement a UART transmitter with configurable baud rate",
        "Create a simple shift register with parallel load",
        "Design a basic FSM for a traffic light controller",
    ]
