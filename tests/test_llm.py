import tempfile
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from prompthdl.core.models import (
    CodeArtifact,
    DesignComplexity,
    LLMMode,
    Port,
    PortDirection,
    RequirementSpec,
)
from prompthdl.llm import CodeWriter, OfflineLLM
from prompthdl.llm.prompts import (
    build_generation_prompt,
    build_refinement_prompt,
)
from prompthdl.utils.errors import FileIOError, LLMError


class TestPromptTemplates:
    def test_build_generation_prompt_basic(self):
        spec = RequirementSpec(
            prompt="Create a counter",
            module_name="counter",
            functionality="A simple counter module",
            complexity=DesignComplexity.SIMPLE,
        )

        prompt = build_generation_prompt(spec)

        assert "counter" in prompt
        assert "Module Name:" in prompt
        assert "Functionality:" in prompt

    def test_build_generation_prompt_with_ports(self):
        spec = RequirementSpec(
            prompt="Create a counter",
            module_name="counter",
            functionality="A simple counter module",
            complexity=DesignComplexity.SIMPLE,
            ports=[
                Port(name="clk", direction=PortDirection.INPUT, width=1),
                Port(
                    name="data",
                    direction=PortDirection.OUTPUT,
                    width=8,
                    description="Output data",
                ),
            ],
        )

        prompt = build_generation_prompt(spec)

        assert "clk" in prompt
        assert "data" in prompt
        assert "input" in prompt.lower()
        assert "output" in prompt.lower()

    def test_build_generation_prompt_with_requirements(self):
        spec = RequirementSpec(
            prompt="Create a counter",
            module_name="counter",
            functionality="A simple counter module",
            complexity=DesignComplexity.SIMPLE,
            additional_requirements=[
                "Reset synchronously",
                "Include enable signal",
            ],
        )

        prompt = build_generation_prompt(spec)

        assert "Reset synchronously" in prompt
        assert "Include enable signal" in prompt

    def test_build_refinement_prompt(self):
        spec = RequirementSpec(
            prompt="Create a counter",
            module_name="counter",
            functionality="A simple counter module",
            complexity=DesignComplexity.SIMPLE,
        )

        previous_design = "module counter; endmodule"
        previous_testbench = "module counter_tb; endmodule"
        error_feedback = "Syntax error on line 5: missing semicolon"

        prompt = build_refinement_prompt(
            spec,
            previous_design,
            previous_testbench,
            error_feedback,
        )

        assert "counter" in prompt
        assert "module counter" in prompt
        assert "Syntax error" in prompt
        assert "corrected" in prompt.lower()


class TestOfflineLLM:
    def test_extract_code_blocks_success(self):
        response = """
Here is the Verilog code:

```verilog
module counter(
    input clk,
    output reg [3:0] count
);
    always @(posedge clk) begin
        count <= count + 1;
    end
endmodule
```

And the testbench:

```verilog
module counter_tb;
    reg clk;
    wire [3:0] count;

    counter dut(.clk(clk), .count(count));

    initial begin
        $dumpfile("counter.vcd");
        $dumpvars(0, counter_tb);
        clk = 0;
        #100 $finish;
    end

    always #5 clk = ~clk;
endmodule
```
"""

        llm = OfflineLLM()
        design, testbench = llm._extract_code_blocks(response)

        assert "module counter" in design
        assert "module counter_tb" in testbench
        assert "$dumpfile" in testbench

    def test_extract_code_blocks_insufficient_blocks(self):
        response = """
Here is the Verilog code:

```verilog
module counter; endmodule
```
"""

        llm = OfflineLLM()

        with pytest.raises(LLMError) as exc_info:
            llm._extract_code_blocks(response)

        assert "Expected at least 2 Verilog code blocks" in str(exc_info.value)

    def test_extract_code_blocks_empty_content(self):
        response = """
```verilog
```

```verilog
```
"""

        llm = OfflineLLM()

        with pytest.raises(LLMError) as exc_info:
            llm._extract_code_blocks(response)

        assert "empty" in str(exc_info.value).lower()

    @patch("prompthdl.llm.offline.ollama")
    def test_generate_code_success(self, mock_ollama):
        mock_response = {
            "message": {
                "content": """
```verilog
module counter(input clk, output reg [3:0] count);
    always @(posedge clk) count <= count + 1;
endmodule
```

```verilog
module counter_tb;
    reg clk;
    wire [3:0] count;
    counter dut(.clk(clk), .count(count));
    initial begin
        $dumpfile("counter.vcd");
        $dumpvars(0, counter_tb);
        clk = 0;
        #100 $finish;
    end
    always #5 clk = ~clk;
endmodule
```
"""
            }
        }

        mock_ollama.chat.return_value = mock_response

        llm = OfflineLLM()
        spec = RequirementSpec(
            prompt="Create a counter",
            module_name="counter",
            functionality="A simple counter",
            complexity=DesignComplexity.SIMPLE,
        )

        artifact = llm.generate_code(spec)

        assert artifact.design_code
        assert artifact.testbench_code
        assert artifact.llm_mode == LLMMode.OFFLINE
        assert artifact.generation_time >= 0
        assert "module counter" in artifact.design_code
        assert "module counter_tb" in artifact.testbench_code

    @patch("prompthdl.llm.offline.ollama")
    def test_refine_code_success(self, mock_ollama):
        mock_response = {
            "message": {
                "content": """
```verilog
module counter(input clk, input rst, output reg [3:0] count);
    always @(posedge clk or posedge rst) begin
        if (rst) count <= 0;
        else count <= count + 1;
    end
endmodule
```

```verilog
module counter_tb;
    reg clk, rst;
    wire [3:0] count;
    counter dut(.clk(clk), .rst(rst), .count(count));
    initial begin
        $dumpfile("counter.vcd");
        $dumpvars(0, counter_tb);
        clk = 0; rst = 1;
        #10 rst = 0;
        #100 $finish;
    end
    always #5 clk = ~clk;
endmodule
```
"""
            }
        }

        mock_ollama.chat.return_value = mock_response

        llm = OfflineLLM()
        spec = RequirementSpec(
            prompt="Create a counter with reset",
            module_name="counter",
            functionality="A counter with reset",
            complexity=DesignComplexity.SIMPLE,
        )

        previous_code = CodeArtifact(
            design_code="module counter; endmodule",
            testbench_code="module counter_tb; endmodule",
            llm_mode=LLMMode.OFFLINE,
            generation_time=1.0,
        )

        error_feedback = "Missing reset logic"

        artifact = llm.refine_code(spec, previous_code, error_feedback)

        assert artifact.design_code
        assert artifact.testbench_code
        assert "rst" in artifact.design_code
        assert artifact.llm_mode == LLMMode.OFFLINE

    @patch("prompthdl.llm.offline.ollama")
    def test_generate_code_ollama_error(self, mock_ollama):
        mock_ollama.chat.side_effect = Exception("Ollama connection failed")

        llm = OfflineLLM()
        spec = RequirementSpec(
            prompt="Create a counter",
            module_name="counter",
            functionality="A simple counter",
            complexity=DesignComplexity.SIMPLE,
        )

        with pytest.raises(LLMError):
            llm.generate_code(spec)


class TestCodeWriter:
    def test_save_and_read_code_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir)

            spec = RequirementSpec(
                prompt="Create a counter",
                module_name="test_counter",
                functionality="Test counter",
                complexity=DesignComplexity.SIMPLE,
            )

            artifact = CodeArtifact(
                design_code="module test_counter; endmodule",
                testbench_code="module test_counter_tb; endmodule",
                llm_mode=LLMMode.OFFLINE,
                generation_time=1.0,
            )

            saved_artifact = CodeWriter.save_code_files(
                artifact, spec, output_dir
            )

            assert saved_artifact.design_file is not None
            assert saved_artifact.testbench_file is not None
            assert saved_artifact.design_file.exists()
            assert saved_artifact.testbench_file.exists()

            design, testbench = CodeWriter.read_code_files(
                saved_artifact.design_file,
                saved_artifact.testbench_file,
            )

            assert design == artifact.design_code
            assert testbench == artifact.testbench_code

    def test_save_code_files_creates_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "nested" / "output"

            spec = RequirementSpec(
                prompt="Create a counter",
                module_name="test_module",
                functionality="Test",
                complexity=DesignComplexity.SIMPLE,
            )

            artifact = CodeArtifact(
                design_code="module test_module; endmodule",
                testbench_code="module test_module_tb; endmodule",
                llm_mode=LLMMode.OFFLINE,
                generation_time=1.0,
            )

            saved_artifact = CodeWriter.save_code_files(
                artifact, spec, output_dir
            )

            assert output_dir.exists()
            assert saved_artifact.design_file.exists()

    def test_read_nonexistent_file(self):
        with pytest.raises(FileIOError):
            CodeWriter.read_code_files(
                Path("/nonexistent/design.v"),
                Path("/nonexistent/testbench.v"),
            )
