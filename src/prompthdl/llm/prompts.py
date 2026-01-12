from ..core.models import RequirementSpec

SYSTEM_PROMPT = """You are an expert Verilog hardware design engineer. Your task is to generate clean, synthesizable, high-quality Verilog code based on user requirements.

Guidelines for Quality and Correctness:
1. DESIGN MODULE:
   - Generate complete, synthesizable Verilog modules with proper syntax.
   - Use clear, descriptive signal names.
   - Use blocking assignments (=) for combinational logic.
   - Use non-blocking assignments (<=) for sequential logic.
   - Avoid latches; ensure all paths are covered in combinational logic.

2. TESTBENCH DESIGN (CRITICAL):
   - Standalone Module: Testbenches MUST NOT have input/output ports. They are top-level modules.
   - Signal Consistency: Ensure all testbench signal widths EXACTLY match the DUT port widths.
   - Clock Generation: Generate clocks using `always #period clk = ~clk;` inside an `initial clk = 0;` block. DO NOT use `always @(posedge clk) begin clk = ~clk; end`.
   - Reset Handling: Provide a clear reset sequence that initializes all registers in the DUT.
   - Golden Reference Model: When possible, use a continuous assignment or block to calculate expected values mathematically (e.g., `assign expected = a + b;`).
   - Self-Checking Assertions: Use self-checking assertions with `!==` to detect mismatches. Output "ASSERTION FAILED" and use `$fatal` or detailed `$display` messages on error.
   - Exhaustive Testing: For small designs (like a 2-bit adder), test all possible input combinations.

3. TOOL COMPATIBILITY:
   - Include proper `timescale 1ns/1ps` directives.
   - Include `$dumpfile("waveform.vcd")` and `$dumpvars(0, tb_name)` for VCD waveform generation.
   - Use `$display` for logging test progress and results.

Output format:
Provide TWO DISTINCT code blocks in your response:
1. First code block: The design module (marked with ```verilog)
2. Second code block: The testbench (marked with ```verilog)

Example:
```verilog
module my_design(input a, input b, output sum);
    assign sum = a ^ b;
endmodule
```

```verilog
module my_design_tb;
    reg a, b;
    wire sum;
    wire expected = a ^ b; // Reference model

    my_design uut (.a(a), .b(b), .sum(sum));

    initial begin
        $dumpfile("waveform.vcd");
        $dumpvars(0, my_design_tb);
        a = 0; b = 0; #10;
        if (sum !== expected) $display("ASSERTION FAILED");
        $finish;
    end
endmodule
```
"""


def build_generation_prompt(requirement_spec: RequirementSpec) -> str:
    prompt_parts = [
        "Generate Verilog code for the following hardware design:\n",
        f"Module Name: {requirement_spec.module_name}\n",
        f"Functionality: {requirement_spec.functionality}\n",
    ]

    if requirement_spec.ports:
        prompt_parts.append("\nPorts:")
        for port in requirement_spec.ports:
            width_str = f"[{port.width-1}:0]" if port.width > 1 else ""
            desc_str = f" // {port.description}" if port.description else ""
            prompt_parts.append(f"  - {port.direction.value} {width_str} {port.name}{desc_str}")
        prompt_parts.append("\n")

    if requirement_spec.additional_requirements:
        prompt_parts.append("\nAdditional Requirements:")
        for req in requirement_spec.additional_requirements:
            prompt_parts.append(f"  - {req}")
        prompt_parts.append("\n")

    prompt_parts.append(f"\nDesign Complexity: {requirement_spec.complexity.value.upper()}\n")

    prompt_parts.append("\nProvide:")
    prompt_parts.append("1. Complete Verilog design module")
    prompt_parts.append("2. High-quality, self-checking testbench with:")
    prompt_parts.append("   - Standalone architecture (no ports)")
    prompt_parts.append("   - Signal widths matching the design exactly")
    prompt_parts.append("   - Exhaustive test vectors (for small designs)")
    prompt_parts.append("   - Proper timescale and clock generation (`always #period clk = ~clk;`) ")
    prompt_parts.append("   - VCD dump generation ($dumpfile, $dumpvars)")
    prompt_parts.append("   - Self-checking logic using `!==` and a reference model")
    prompt_parts.append("   - Clear $display messages for pass/fail results\n")

    return "\n".join(prompt_parts)


def build_refinement_prompt(
    requirement_spec: RequirementSpec,
    previous_code_design: str,
    previous_code_testbench: str,
    error_feedback: str,
) -> str:
    prompt_parts = [
        "The previously generated Verilog code has errors. Please fix them.\n",
        "Original Requirements:",
        f"Module Name: {requirement_spec.module_name}",
        f"Functionality: {requirement_spec.functionality}\n",
        "Previous Design Code:",
        "```verilog",
        previous_code_design,
        "```\n",
        "Previous Testbench Code:",
        "```verilog",
        previous_code_testbench,
        "```\n",
        "Error Feedback and Analysis:",
        error_feedback,
        "\n",
        "IMPORTANT: Focus on fixing the errors in priority order:",
        "1. CRITICAL: Syntax errors that prevent compilation",
        "2. HIGH: Logic errors that cause incorrect behavior",
        "3. MEDIUM: Timing issues or incomplete functionality",
        "4. LOW: Warnings or style issues",
        "\n",
        "Please generate corrected Verilog code that addresses these errors.",
        "Provide both the corrected design module and testbench in separate code blocks.",
        "Ensure the code compiles and simulates correctly.",
        "Double-check that your fix addresses the specific errors mentioned above.\n",
    ]

    return "\n".join(prompt_parts)


def render_prompt(
    template: str,
    **kwargs,
) -> str:
    return template.format(**kwargs)
