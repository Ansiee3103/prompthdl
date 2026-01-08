from typing import Optional

from ..core.models import RequirementSpec


SYSTEM_PROMPT = """You are an expert Verilog hardware design engineer. Your task is to generate clean, synthesizable Verilog code based on user requirements.

Guidelines:
1. Generate complete, working Verilog modules with proper syntax
2. Follow IEEE 1364-2001 Verilog standard
3. Include both the design module and a comprehensive testbench
4. Use clear, descriptive signal names
5. Add proper timescale directives
6. Include $dumpfile and $dumpvars for VCD waveform generation in testbenches
7. Use non-blocking assignments (<=) in sequential logic
8. Use blocking assignments (=) in combinational logic
9. Avoid latches unless explicitly required
10. Include proper initial blocks and reset logic

Output format:
Provide TWO code blocks in your response:
1. First code block: The design module (marked with ```verilog)
2. Second code block: The testbench (marked with ```verilog)

Separate the blocks with a clear label like "// TESTBENCH" or "Design:" and "Testbench:".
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
            prompt_parts.append(
                f"  - {port.direction.value} {width_str} {port.name}{desc_str}"
            )
        prompt_parts.append("\n")

    if requirement_spec.additional_requirements:
        prompt_parts.append("\nAdditional Requirements:")
        for req in requirement_spec.additional_requirements:
            prompt_parts.append(f"  - {req}")
        prompt_parts.append("\n")

    prompt_parts.append(
        f"\nDesign Complexity: {requirement_spec.complexity.value.upper()}\n"
    )

    prompt_parts.append("\nProvide:")
    prompt_parts.append("1. Complete Verilog design module")
    prompt_parts.append("2. Comprehensive testbench with:")
    prompt_parts.append("   - Test vectors covering all functionality")
    prompt_parts.append("   - Proper timescale and clock generation (if needed)")
    prompt_parts.append("   - VCD dump generation ($dumpfile, $dumpvars)")
    prompt_parts.append("   - Display statements showing test results")
    prompt_parts.append(
        "   - Assertions or checks to verify correct behavior\n"
    )

    return "\n".join(prompt_parts)


def build_refinement_prompt(
    requirement_spec: RequirementSpec,
    previous_code_design: str,
    previous_code_testbench: str,
    error_feedback: str,
) -> str:
    prompt_parts = [
        "The previously generated Verilog code has errors. Please fix them.\n",
        f"Original Requirements:",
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
