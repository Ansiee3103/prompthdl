# Product Requirements Document: PromptHDL

## 1. Overview

**Product Name**: PromptHDL  
**Version**: 1.0  
**Target Users**: Hardware engineers  
**Purpose**: An intelligent CLI tool that converts natural language descriptions into verified Verilog HDL code (both design and testbench) using a hybrid offline-online LLM approach with automated simulation and self-correction.

## 2. Product Vision

PromptHDL aims to accelerate hardware design workflows by enabling engineers to describe hardware functionality in natural language and receive production-ready, verified Verilog code. The tool emphasizes privacy (offline-first), accuracy (hybrid LLM approach), and reliability (automated verification loop).

## 3. Target Audience

**Primary Users**: Professional hardware engineers working on:
- Digital circuit design
- RTL development
- FPGA prototyping
- ASIC design
- Hardware verification

**User Expertise Level**: Engineers familiar with Verilog syntax and hardware design principles who want to accelerate their development process.

## 4. Core Features

### 4.1 Natural Language Input Processing
**Description**: Parse and extract functional hardware requirements from human-readable text descriptions.

**Requirements**:
- Accept natural language input via CLI arguments or file
- Support multi-line descriptions with complex specifications
- Extract key requirements: module name, inputs/outputs, functionality, timing constraints
- Handle various description styles (informal to formal specifications)
- Validate completeness of requirements before proceeding

**Input Examples**:
- "Create a 4-bit ripple carry adder with carry-in and carry-out"
- "Design an 8-bit ALU supporting ADD, SUB, AND, OR, XOR operations with zero flag"
- "Build a UART transmitter with configurable baud rate and 8N1 format"

### 4.2 Offline LLM Generation
**Description**: Generate initial Verilog code locally using an offline LLM model.

**Requirements**:
- **Model Selection**: Use DeepSeek Coder or CodeLlama (7B/13B/34B) for high-accuracy Verilog generation
- Run entirely offline to ensure privacy and low latency
- Generate both design module and testbench code
- Support all Verilog complexity levels:
  - Combinational logic (adders, multiplexers, decoders)
  - Sequential logic (flip-flops, registers, FSMs)
  - Complex modules (ALUs, memory controllers, FIFOs)
  - System-level designs (processors, communication interfaces)
- Apply best practices: proper module structure, parameterization, coding style
- Maximum generation time: 30 seconds per attempt

**Outputs**:
- Design file: `<module_name>.v`
- Testbench file: `<module_name>_tb.v`

### 4.3 Hybrid LLM Refinement
**Description**: Fallback to online OpenAI API when offline model fails or for complex logic refinement.

**Requirements**:
- **Trigger Conditions**:
  - Offline LLM fails to generate valid code after 1-2 attempts
  - Simulation errors persist after offline correction attempts
  - Complex logic requiring advanced reasoning
- **Online Model**: OpenAI GPT-4 or GPT-4-Turbo via API
- Send sanitized error messages and code context (no sensitive data)
- Maintain conversation context for iterative refinement
- Handle API rate limits and errors gracefully
- Provide clear user feedback when switching from offline to online mode

**Error Detection Categories**:
- Syntax errors (compilation failures)
- Semantic errors (incorrect logic implementation)
- Simulation mismatches (functional errors)
- Timing violations
- Incomplete module definitions

### 4.4 Simulation & Error Correction
**Description**: Automatically compile with Icarus Verilog, simulate, and analyze waveforms with GTKWave without user intervention.

**Requirements**:
- **Compilation Tool**: Icarus Verilog (iverilog + vvp)
  - Compile design and testbench using `iverilog`
  - Execute simulation using `vvp` to generate VCD waveform file
- **Simulation Analysis Tool**: GTKWave
  - Automatically open and analyze generated VCD waveforms
  - Parse waveform data for functional verification
  - Extract signal transitions and timing information
- **Automated Process**:
  1. Compile design and testbench with `iverilog`
  2. Run simulation with `vvp` to generate VCD file
  3. Automatically launch GTKWave to analyze waveforms (or parse VCD programmatically)
  4. Parse simulation output and waveform for errors/warnings
  5. Analyze signal patterns for functional correctness
  6. Extract specific error details (line numbers, signal mismatches)
  7. Display human-readable simulation results (signal traces, timing info)
- **Output Display**:
  - Show key signal transitions and values from GTKWave analysis
  - Display testbench assertion results (PASS/FAIL)
  - Present timing information extracted from waveforms
  - Summarize functional behavior in plain language
- **Error Reporting**: Provide detailed error context back to LLM for correction
- **Timeout Handling**: Kill simulations exceeding 60 seconds
- Support parameterized testbenches for comprehensive testing
- **No Manual Steps**: User never needs to manually run iverilog, vvp, or open GTKWave

### 4.5 Self-Correcting Feedback Loop
**Description**: Iteratively refine generated code until it meets functional requirements.

**Requirements**:
- **Iteration Strategy**:
  - Attempt 1-2: Offline LLM correction
  - Attempt 3+: Switch to online API (OpenAI)
  - Maximum iterations: 5
- **Success Criteria**:
  - Clean compilation (no syntax errors)
  - Successful simulation execution
  - All testbench assertions pass
  - No timing violations (if specified)
- **Feedback Loop Components**:
  - Error classification (syntax, logic, timing)
  - Context-aware correction prompts
  - Progressive refinement (fix critical errors first)
  - Human intervention option after max iterations
- **Output on Success**:
  - Final verified design code
  - Final testbench code
  - Simulation waveform file (.vcd)
  - Summary report (iterations, error types fixed)

## 5. User Workflow

### 5.1 Fully Automated Process
**User provides**: Natural language prompt only  
**System handles**: Code generation → Compilation → Simulation → Error correction → Results display

No manual intervention required for simulation or testing.

### 5.2 Basic Usage
```bash
prompthdl "Create an 8-bit counter with synchronous reset and enable"
```

### 5.3 Advanced Usage
```bash
# From file input
prompthdl --input requirements.txt --output ./output

# With custom configuration
prompthdl "Design a FIFO buffer" --depth 16 --width 8 --openai-key sk-xxx

# Verbose mode with waveform display
prompthdl "Build a PWM generator" --verbose --show-waveform
```

### 5.4 Expected Output (Fully Automated)
```
[PromptHDL] Parsing requirements...
[PromptHDL] Generating design with offline LLM (DeepSeek Coder)...
[PromptHDL] ✓ Generated: counter_8bit.v, counter_8bit_tb.v
[PromptHDL] Compiling with Icarus Verilog...
[PromptHDL] ✓ Compilation successful
[PromptHDL] Running simulation...
[PromptHDL] ✓ Simulation completed (234 ns)
[PromptHDL] Analyzing results...
[PromptHDL] ✓ All testbench assertions passed
[PromptHDL] ✓ Functional verification complete

[PromptHDL] === SIMULATION RESULTS ===
[PromptHDL] Counter output: 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 0 (rollover)
[PromptHDL] Reset functionality: PASS
[PromptHDL] Enable control: PASS
[PromptHDL] Timing: PASS

[PromptHDL] Files saved to ./output/
[PromptHDL] - counter_8bit.v (design)
[PromptHDL] - counter_8bit_tb.v (testbench)
[PromptHDL] - counter_8bit.vcd (waveform)
[PromptHDL] - simulation.log (detailed output)
```

## 6. Technical Requirements

### 6.1 Dependencies
- **Python**: 3.9+ (primary implementation language)
- **Offline LLM**: DeepSeek Coder 6.7B or CodeLlama 13B (via llama.cpp or Ollama)
- **Online API**: OpenAI API (GPT-4/GPT-4-Turbo)
- **Compilation Tool**: 
  - Icarus Verilog (iverilog for compilation, vvp for simulation execution)
- **Simulation Analysis Tool**:
  - GTKWave (for waveform visualization and automated analysis)
- **Libraries**: 
  - LLM inference engine (transformers, llama-cpp-python, or ollama-python)
  - OpenAI Python SDK
  - Click or argparse (CLI framework)
  - VCD parser (pyDigitalWaveTools or vcdvcd) for programmatic waveform analysis

### 6.2 Performance Requirements
- Initial code generation: < 30 seconds (offline)
- Per iteration correction: < 20 seconds (offline), < 10 seconds (online)
- Simulation execution: < 60 seconds per run
- Total workflow completion: < 5 minutes for moderate complexity

### 6.3 Quality Requirements
- **Accuracy**: 85%+ success rate on first offline attempt for simple designs
- **Reliability**: 95%+ success rate after full correction loop
- **Code Quality**: Generated code should follow IEEE Verilog standards
- **Privacy**: No sensitive code sent to online APIs without user consent

### 6.4 Platform Support
- **Primary**: Windows 10/11 (based on current environment)
- **Secondary**: Linux, macOS
- **Architecture**: x64, ARM64 (for Apple Silicon)

## 7. Configuration & Setup

### 7.1 Installation Requirements
- **Required External Tools** (user must pre-install):
  - Icarus Verilog (iverilog + vvp) for compilation and simulation
  - GTKWave for waveform analysis
- Offline LLM model auto-downloaded on first run (with user consent)
- OpenAI API key provided via environment variable or config file

### 7.2 Configuration File
Support `prompthdl.config.json`:
```json
{
  "offline_model": "deepseek-coder:6.7b",
  "online_api": "openai",
  "openai_api_key": "sk-...",
  "max_iterations": 5,
  "simulation_timeout": 60,
  "output_directory": "./output",
  "verbose": false
}
```

## 8. Non-Functional Requirements

### 8.1 Privacy & Security
- Offline-first approach: default to local LLM
- User consent required before sending code to online APIs
- No telemetry or usage data collection without explicit opt-in
- API keys stored securely (environment variables or encrypted config)

### 8.2 Usability
- Clear CLI help documentation
- Informative error messages with suggestions
- Progress indicators for long-running operations
- Colored output for better readability

### 8.3 Maintainability
- Modular architecture (separate modules for parsing, generation, simulation, correction)
- Comprehensive logging for debugging
- Unit tests for core components
- Documentation for each module

## 9. Success Metrics

### 9.1 Functional Success
- Successfully generates and verifies Verilog code for:
  - 100% of simple combinational logic designs
  - 90%+ of sequential logic designs
  - 80%+ of complex module designs
  - 70%+ of system-level designs

### 9.2 User Success
- Reduces time-to-verified-code by 60%+ compared to manual writing
- Generates syntactically correct code on first try 85%+ of the time
- Requires human intervention in < 5% of cases

## 10. Future Enhancements (Out of Scope for v1.0)

- SystemVerilog support
- UVM testbench generation
- Formal verification integration
- GUI interface
- Cloud-based model hosting
- Multi-language support (VHDL, Chisel)
- Integration with EDA tools (Vivado, Quartus)
- Code optimization suggestions
- Power and area estimation

## 11. Constraints & Assumptions

### 11.1 Assumptions
- Users have basic Verilog knowledge to validate outputs
- Icarus Verilog and GTKWave are correctly installed
- Sufficient system resources for running local LLM (8GB+ RAM, 4GB+ GPU VRAM recommended)
- Internet connection available for online API fallback

### 11.2 Constraints
- Offline LLM model size limited by user's hardware capabilities
- Online API usage subject to rate limits and costs
- Compilation performed by Icarus Verilog (iverilog/vvp)
- Waveform analysis performed by GTKWave
- Simulation complexity limited by Icarus Verilog capabilities
- Generated code targets synthesis tools (not behavioral simulation only)

## 12. Open Questions & Decisions

### 12.1 Decisions Made
- **CLI-first approach**: Aligns with hardware engineer workflows
- **Offline model**: DeepSeek Coder or CodeLlama for high accuracy
- **Online fallback**: OpenAI GPT-4 for complex cases
- **Dual output**: Both design and testbench generated
- **Early online escalation**: Switch after 1-2 offline failures

### 12.2 Implementation Details (Deferred to Technical Spec)
- Specific prompt engineering strategies for Verilog generation
- VCD waveform parsing algorithms
- Error classification taxonomy
- LLM inference optimization techniques
- Testbench template structure
