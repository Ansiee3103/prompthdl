# PromptHDL Example Prompts

This directory contains example natural language prompts for generating Verilog hardware modules using PromptHDL.

## Usage

Run any example with:

```bash
prompthdl --input examples/01_simple_counter.txt
```

Or specify an output directory:

```bash
prompthdl --input examples/07_8bit_alu.txt --output ./my_designs
```

## Examples Overview

| # | Module | Complexity | Description |
|---|--------|------------|-------------|
| 01 | counter_4bit | Simple | 4-bit binary counter with reset |
| 02 | dff | Simple | D flip-flop with synchronous reset |
| 03 | full_adder | Simple | 1-bit full adder (combinational) |
| 04 | adder_8bit | Simple | 8-bit ripple carry adder |
| 05 | shift_register_8bit | Moderate | 8-bit serial-in parallel-out shift register |
| 06 | mux_4to1 | Simple | 4-to-1 multiplexer with 8-bit data |
| 07 | alu_8bit | Moderate | 8-bit ALU with multiple operations |
| 08 | bcd_counter | Moderate | BCD counter (0-9) with enable |
| 09 | pulse_gen | Moderate | Configurable pulse generator |
| 10 | fifo_8x4 | Complex | 4-entry 8-bit FIFO buffer |
| 11 | debouncer | Moderate | Button debouncer with timing |
| 12 | pwm_gen | Moderate | PWM generator with duty cycle control |

## Complexity Levels

- **Simple**: Basic combinational or sequential logic
- **Moderate**: Multi-functional blocks with control logic
- **Complex**: Memory elements, state machines, or multi-component designs

## Tips for Writing Your Own Prompts

1. **Be Specific**: Clearly specify module name, ports, and functionality
2. **Include Details**: Mention clock edges, reset behavior, bit widths
3. **Describe Behavior**: Explain what should happen on each clock cycle
4. **Special Cases**: Note edge cases, wrapping behavior, or constraints
5. **Structure**: Use clear formatting with bullet points or sections

## Example Prompt Template

```
Create a [module type] with the following specifications:
- Module name: [name]
- Input ports: [list ports with widths]
- Output ports: [list ports with widths]
- Functionality: [describe behavior]
- Special conditions: [reset, enable, etc.]
```

## Testing

All generated designs will include testbenches that:
- Test basic functionality
- Exercise edge cases
- Generate VCD waveform files
- Include assertions for verification

View waveforms with:

```bash
prompthdl --input examples/01_simple_counter.txt --show-waveform
```
