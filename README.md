# PromptHDL.

Natural language to Verilog HDL generator with automated simulation and verification.

## Features

- **Natural Language Input Processing** – Extracts functional hardware requirements from human-readable descriptions
- **Offline LLM Generation** – Provides initial Verilog code locally using DeepSeek Coder, ensuring privacy and low latency
- **Hybrid LLM Refinement** – Handles complex logic, detects errors, and corrects generated code using offline and online models
- **Simulation & Error Correction** – Simulates generated code using Icarus Verilog and GTKWave for waveform analysis
- **Self-Correcting Feedback Loop** – Ensures final Verilog code meets desired functionality with minimal human intervention

## Prerequisites

- Python 3.9 or higher
- [Icarus Verilog](http://iverilog.icarus.com/) (`iverilog` and `vvp` commands)
- [GTKWave](http://gtkwave.sourceforge.net/) (optional, for waveform viewing)
- [Ollama](https://ollama.ai/) with DeepSeek Coder model
- OpenAI API key (optional, for complex refinement tasks)

## Installation

### 1. Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install iverilog gtkwave
```

**macOS:**
```bash
brew install icarus-verilog gtkwave
```

**Windows:**
Download and install from:
- [Icarus Verilog Windows](http://bleyer.org/icarus/)
- [GTKWave Windows](http://gtkwave.sourceforge.net/)

### 2. Install Ollama and Model

```bash
# Install Ollama (see https://ollama.ai/)
curl -fsSL https://ollama.ai/install.sh | sh

# Pull DeepSeek Coder model
ollama pull codellama:7b
ollama pull llama3.2:3b
```

### 3. Install PromptHDL

```bash
# Clone the repository
git clone <repository-url>
cd prompthdl

# Install in development mode
pip install -e .

# Or install with development dependencies
pip install -e ".[dev]"
```

### 4. Configuration

Create a `.env` file in your project directory:

```bash
# Optional: OpenAI API key for complex refinement
OPENAI_API_KEY=your_api_key_here
```

Or create `prompthdl.config.json`:

```json
{
    "offline_model": "codellama:7b",
    "online_model": "gpt-4",
    "max_iterations": 5,
    "simulation_timeout": 60,
    "output_dir": "./output"
}
```

## Usage

### Check Dependencies

Before using PromptHDL, verify all dependencies are installed:

```bash
prompthdl check-deps
```

This will check for:
- Icarus Verilog (iverilog, vvp)
- GTKWave (optional)
- Ollama and models
- Python libraries

### Basic Usage

```bash
prompthdl "Create a 4-bit counter with synchronous reset"
```

### Advanced Options

```bash
# Specify input file
prompthdl --input examples/01_simple_counter.txt

# Specify output directory
prompthdl --output ./my_designs "Create an 8-bit ALU"

# Enable verbose logging (shows detailed progress and verification results)
prompthdl --verbose "Create a UART transmitter"

# Allow online LLM for complex refinement (requires OpenAI API key)
prompthdl --allow-online --openai-key sk-... "Create a complex FSM"

# Show waveform after simulation
prompthdl --show-waveform "Create a simple counter"

# Customize iteration limits and timeouts
prompthdl --max-iterations 8 --timeout 120 "Create an 8-bit multiplier"

# Use different models
prompthdl --offline-model codellama:7b --online-model gpt-4 "Create a FIFO buffer"
```

### Using Configuration File

```bash
prompthdl --config my_config.json "Create a shift register"
```

### Help and Documentation

```bash
# View all options
prompthdl --help

# View version
prompthdl --version

# Check dependencies
prompthdl check-deps
```

## Example Prompts

See the `examples/` directory for 12+ sample prompts covering various design complexities:

- **Simple Designs**: Counters, flip-flops, full adders, multiplexers
- **Moderate Designs**: ALU, shift registers, BCD counters, pulse generators, PWM
- **Complex Designs**: FIFO buffers, UART modules, FSMs

Run any example:
```bash
prompthdl --input examples/01_simple_counter.txt
prompthdl --input examples/07_8bit_alu.txt --verbose
prompthdl --input examples/10_fifo_buffer.txt --show-waveform
```

See `examples/README.md` for a complete list and tips on writing your own prompts.

## Output

PromptHDL generates:

- `<module_name>.v` - Verilog design file
- `<module_name>_tb.v` - Testbench file
- `<module_name>.vcd` - Simulation waveform (VCD format)
- `simulation.log` - Simulation output and logs

## Development

### Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src/prompthdl --cov-report=html

# Run specific test file
pytest tests/test_parser.py -v
```

### Code Quality

```bash
# Type checking
mypy src/prompthdl

# Linting
ruff check src/ tests/

# Formatting
black src/ tests/
```

## How It Works

1. **Parse Requirements**: Natural language prompt is analyzed to extract module specifications
2. **Generate Code**: Offline LLM (DeepSeek Coder) generates initial Verilog design and testbench
3. **Compile**: Icarus Verilog compiles the generated code
4. **Simulate**: VVP runs the simulation and generates VCD waveform
5. **Verify**: Analyzes simulation results, checks for errors
6. **Refine** (if needed): If errors are found, the LLM refines the code based on error feedback
7. **Escalate** (optional): Complex errors can trigger online LLM (GPT-4) for better refinement

This feedback loop continues until the code passes verification or reaches the maximum iteration limit.

## Troubleshooting

### Ollama Connection Error
Ensure Ollama is running:
```bash
ollama serve
```

### Icarus Verilog Not Found
Verify installation:
```bash
iverilog -v
vvp -v
```

Or run the dependency checker:
```bash
prompthdl check-deps
```

### Model Not Found
Pull the required model:
```bash
ollama pull codellama:7b
```

### Online API Privacy Concerns
PromptHDL will ask for explicit consent before sending any data to OpenAI. You can review:
- What data will be transmitted
- Privacy implications
- Option to decline

Use `--allow-online` flag and you'll be prompted before any API calls.

### Simulation Timeout
If your design is complex and simulation takes too long:
```bash
prompthdl --timeout 300 "your prompt here"  # 5 minutes
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      User Interface (CLI)                    │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                   NLP Parser & Validator                     │
│  • Extract module specs    • Validate requirements           │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                    Orchestrator Engine                       │
│  • Manage pipeline   • Coordinate feedback loop              │
└─────┬───────────────────────────────────────────────────────┘
      │
      ├──► LLM Manager (Offline → Online Escalation)
      │    ├─ DeepSeek Coder (Ollama)
      │    └─ GPT-4 (OpenAI) [Optional]
      │
      ├──► Verilog Compiler (iverilog)
      │    └─ Syntax & compilation error detection
      │
      ├──► Simulator (vvp)
      │    └─ Generate VCD waveforms
      │
      └──► Verifier
           ├─ VCD analysis
           ├─ Error classification
           └─ Suggestion generation
```

## Configuration Options

| Option | Default | Description |
|--------|---------|-------------|
| `offline_model` | `codellama:7b` | Ollama model for offline generation |
| `online_model` | `gpt-4` | OpenAI model for online refinement |
| `ollama_host` | `http://localhost:11434` | Ollama server URL |
| `openai_api_key` | `None` | OpenAI API key (from env or config) |
| `max_iterations` | `5` | Maximum refinement attempts (1-10) |
| `simulation_timeout` | `60` | Simulation timeout in seconds (10-600) |
| `output_dir` | `./output` | Directory for generated files |
| `verbose` | `false` | Enable detailed logging |
| `auto_open_waveform` | `false` | Auto-open GTKWave after simulation |
| `allow_online` | `false` | Enable online LLM usage |

## License

MIT License

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Run `pytest`, `black`, and `ruff`
5. Submit a pull request

## Acknowledgments

- [DeepSeek Coder](https://github.com/deepseek-ai/codellama:7b) - Offline code generation model
- [Ollama](https://ollama.ai/) - Local LLM runtime
- [Icarus Verilog](http://iverilog.icarus.com/) - Open-source Verilog compiler
- [GTKWave](http://gtkwave.sourceforge.net/) - Waveform viewer
