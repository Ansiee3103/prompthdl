# PromptHDL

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
ollama pull deepseek-coder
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
    "offline_model": "deepseek-coder",
    "online_model": "gpt-4",
    "max_iterations": 5,
    "simulation_timeout": 60,
    "output_dir": "./output"
}
```

## Usage

### Basic Usage

```bash
prompthdl "Create a 4-bit counter with synchronous reset"
```

### Advanced Options

```bash
# Specify input file
prompthdl --input requirements.txt

# Specify output directory
prompthdl --output ./my_designs "Create an 8-bit ALU"

# Enable verbose logging
prompthdl --verbose "Create a UART transmitter"

# Allow online LLM for complex refinement
prompthdl --allow-online --openai-key sk-... "Create a complex FSM"

# Show waveform after simulation
prompthdl --show-waveform "Create a simple counter"
```

### Using Configuration File

```bash
prompthdl --config my_config.json "Create a shift register"
```

## Example Prompts

See the `examples/` directory for sample prompts:

- `examples/simple_counter.txt` - Basic 4-bit counter
- `examples/alu_8bit.txt` - 8-bit ALU with multiple operations
- `examples/uart_tx.txt` - UART transmitter module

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

### Model Not Found
Pull the required model:
```bash
ollama pull deepseek-coder
```

## License

MIT License

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.
