# Technical Specification: PromptHDL

## 1. Technical Context

### 1.1 Technology Stack

**Language**: Python 3.9+

**Core Dependencies**:
- **LLM Interface**:
  - `ollama-python` (v0.1.9+) - Primary offline LLM integration via Ollama
  - `openai` (v1.0+) - Online API fallback
- **CLI Framework**:
  - `click` (v8.1+) - Command-line interface with rich formatting
  - `rich` (v13.0+) - Terminal output formatting and progress indicators
- **VCD Analysis**:
  - `vcdvcd` (v2.3+) - VCD waveform parsing and analysis
- **Utilities**:
  - `pydantic` (v2.0+) - Data validation and configuration management
  - `python-dotenv` (v1.0+) - Environment variable management

**External Tools** (user-installed):
- Icarus Verilog (iverilog v11.0+, vvp)
- GTKWave (v3.3.100+)
- Ollama runtime (v0.1.0+) with DeepSeek Coder 6.7B model

**Development Dependencies**:
- `pytest` (v7.4+) - Unit testing
- `black` (v23.0+) - Code formatting
- `ruff` (v0.1.0+) - Linting
- `mypy` (v1.5+) - Type checking

### 1.2 Architecture Pattern

**Design Pattern**: Pipeline Architecture with Retry Logic
- Modular pipeline stages: Parse → Generate → Compile → Simulate → Verify → Refine
- Each stage is independent and testable
- Error-driven feedback loop with escalation strategy

**Key Architectural Principles**:
1. **Separation of Concerns**: Each module handles one responsibility
2. **Offline-First**: Default to local LLM, escalate to online when needed
3. **Fail-Safe**: Graceful degradation with clear user feedback
4. **Testability**: All components independently testable with mock data

## 2. Implementation Approach

### 2.1 System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      CLI Interface                       │
│                    (click + rich)                        │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────┐
│                  Orchestrator Engine                     │
│          (Manages pipeline & retry logic)                │
└──┬────────┬─────────┬─────────┬─────────┬──────────────┘
   │        │         │         │         │
   ▼        ▼         ▼         ▼         ▼
┌──────┐┌──────┐┌──────────┐┌──────┐┌──────────┐
│Parser││LLM   ││Compiler  ││Simu- ││Verifier  │
│      ││Gen   ││Interface ││lator ││          │
└──────┘└──┬───┘└──────────┘└──┬───┘└────┬─────┘
           │                   │         │
           ▼                   ▼         ▼
    ┌──────────┐        ┌──────────┐┌────────┐
    │ Offline  │        │ Icarus   ││VCD     │
    │ LLM      │        │ Verilog  ││Parser  │
    │(Ollama)  │        └──────────┘└────────┘
    └──────────┘
    ┌──────────┐
    │ Online   │
    │ LLM      │
    │(OpenAI)  │
    └──────────┘
```

### 2.2 Core Workflow

```
User Input
    ↓
[1. Parse Requirements]
    ├─ Extract module specs
    ├─ Identify complexity
    └─ Validate completeness
    ↓
[2. Generate Code (Offline LLM)]
    ├─ Design module
    └─ Testbench module
    ↓
[3. Compile (iverilog)]
    ├─ Syntax check
    └─ Generate executable
    ↓
[4. Simulate (vvp)]
    ├─ Run testbench
    └─ Generate VCD
    ↓
[5. Verify (VCD + logs)]
    ├─ Parse waveforms
    ├─ Check assertions
    └─ Extract errors
    ↓
[6. Decision Point]
    ├─ Success? → Output results
    └─ Failure? → Refine
          ↓
    [Retry Strategy]
    ├─ Attempt 1-2: Offline LLM
    ├─ Attempt 3+: Online LLM
    └─ Max 5 attempts
          ↓
    Loop back to [2]
```

### 2.3 LLM Integration Strategy

**Offline LLM (Ollama + DeepSeek Coder)**:
```python
# Structured prompt template
SYSTEM_PROMPT = """You are an expert Verilog HDL designer. 
Generate synthesizable, production-ready Verilog code following IEEE 1364-2005 standards."""

USER_PROMPT = """
Create a Verilog module with the following specifications:
{parsed_requirements}

Generate two files:
1. Design module ({module_name}.v)
2. Testbench module ({module_name}_tb.v)

Requirements:
- Use proper module structure with clear port definitions
- Include comprehensive testbench with self-checking assertions
- Add $dumpfile and $dumpvars for VCD generation
- Follow best practices for naming and coding style
"""

REFINEMENT_PROMPT = """
Previous code had errors. Fix the following issues:
{error_details}

Original specification: {requirements}
Failed code: {previous_code}
"""
```

**Online LLM (OpenAI GPT-4)**:
- Activated after 2 offline failures
- Receives full error context + previous attempts
- Uses function calling for structured code extraction

## 3. Source Code Structure

```
prompthdl/
├── pyproject.toml              # Poetry/pip dependencies
├── README.md                   # User documentation
├── prompthdl.config.json.example  # Example configuration
├── .env.example                # Environment variables template
│
├── src/
│   └── prompthdl/
│       ├── __init__.py
│       ├── __main__.py         # CLI entry point
│       │
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── commands.py     # Click commands
│       │   └── output.py       # Rich console formatting
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── orchestrator.py # Main pipeline coordinator
│       │   ├── config.py       # Configuration management (Pydantic)
│       │   └── models.py       # Data models (RequirementSpec, CodeArtifact, etc.)
│       │
│       ├── parser/
│       │   ├── __init__.py
│       │   ├── nlp_parser.py   # Natural language requirement extraction
│       │   └── validator.py    # Requirement completeness validation
│       │
│       ├── llm/
│       │   ├── __init__.py
│       │   ├── base.py         # Abstract LLM interface
│       │   ├── offline.py      # Ollama integration
│       │   ├── online.py       # OpenAI integration
│       │   ├── prompts.py      # Prompt templates
│       │   └── strategy.py     # Retry/escalation logic
│       │
│       ├── verilog/
│       │   ├── __init__.py
│       │   ├── compiler.py     # Icarus Verilog wrapper (iverilog)
│       │   ├── simulator.py    # VVP execution wrapper
│       │   ├── validator.py    # Code syntax validation
│       │   └── templates.py    # Testbench templates
│       │
│       ├── simulation/
│       │   ├── __init__.py
│       │   ├── vcd_parser.py   # VCD waveform analysis (vcdvcd)
│       │   ├── gtkwave.py      # GTKWave automation (optional viewing)
│       │   └── verifier.py     # Functional correctness checking
│       │
│       └── utils/
│           ├── __init__.py
│           ├── logger.py       # Logging configuration
│           ├── files.py        # File I/O utilities
│           └── errors.py       # Custom exception classes
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Pytest fixtures
│   ├── test_parser.py
│   ├── test_llm.py
│   ├── test_compiler.py
│   ├── test_simulator.py
│   ├── test_verifier.py
│   └── fixtures/
│       ├── sample_prompts.txt
│       ├── reference_designs/  # Known-good Verilog files
│       └── reference_vcds/     # Expected waveforms
│
└── examples/
    ├── simple_counter.txt      # Example prompts
    ├── alu_8bit.txt
    └── uart_tx.txt
```

## 4. Data Models & Interfaces

### 4.1 Core Data Models (Pydantic)

```python
# src/prompthdl/core/models.py

from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from pathlib import Path

class RequirementSpec(BaseModel):
    """Parsed hardware requirements"""
    raw_input: str
    module_name: str
    description: str
    ports: List[dict]  # [{"name": "clk", "direction": "input", "width": 1}]
    functionality: str
    constraints: Optional[dict] = None
    complexity: Literal["simple", "moderate", "complex"] = "moderate"

class CodeArtifact(BaseModel):
    """Generated Verilog code"""
    design_code: str
    testbench_code: str
    module_name: str
    timestamp: str
    generator: Literal["offline", "online"]

class CompilationResult(BaseModel):
    """Compilation output"""
    success: bool
    stdout: str
    stderr: str
    executable_path: Optional[Path] = None
    errors: List[str] = Field(default_factory=list)

class SimulationResult(BaseModel):
    """Simulation execution output"""
    success: bool
    vcd_path: Optional[Path] = None
    log_output: str
    runtime_ns: Optional[int] = None
    errors: List[str] = Field(default_factory=list)

class VerificationResult(BaseModel):
    """Verification analysis"""
    passed: bool
    assertion_results: dict  # {"test_reset": True, "test_count": False}
    signal_analysis: dict    # Parsed from VCD
    error_summary: Optional[str] = None
    suggestions: List[str] = Field(default_factory=list)

class IterationState(BaseModel):
    """Tracks refinement loop state"""
    attempt: int = 1
    max_attempts: int = 5
    current_mode: Literal["offline", "online"] = "offline"
    error_history: List[str] = Field(default_factory=list)
    code_history: List[CodeArtifact] = Field(default_factory=list)
```

### 4.2 LLM Interface

```python
# src/prompthdl/llm/base.py

from abc import ABC, abstractmethod
from prompthdl.core.models import RequirementSpec, CodeArtifact

class LLMInterface(ABC):
    @abstractmethod
    def generate_code(self, spec: RequirementSpec) -> CodeArtifact:
        """Generate initial Verilog code from requirements"""
        pass
    
    @abstractmethod
    def refine_code(
        self, 
        spec: RequirementSpec, 
        previous_code: str, 
        error_feedback: str
    ) -> CodeArtifact:
        """Refine code based on error feedback"""
        pass
```

### 4.3 Configuration Schema

```python
# src/prompthdl/core/config.py

from pydantic import BaseModel, Field
from pathlib import Path

class PromptHDLConfig(BaseModel):
    # LLM Settings
    offline_model: str = "deepseek-coder:6.7b"
    online_api: str = "openai"
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4-turbo"
    
    # Execution Settings
    max_iterations: int = 5
    offline_attempts_before_online: int = 2
    simulation_timeout_seconds: int = 60
    
    # Paths
    output_directory: Path = Path("./output")
    temp_directory: Path = Path("./temp")
    
    # Tools
    iverilog_path: str = "iverilog"
    vvp_path: str = "vvp"
    gtkwave_path: str = "gtkwave"
    
    # UI
    verbose: bool = False
    show_waveform: bool = False
    color_output: bool = True
```

## 5. Delivery Phases

### Phase 1: Core Infrastructure (Week 1)
**Deliverables**:
- Project setup (pyproject.toml, directory structure)
- Configuration management (config.py, .env handling)
- CLI framework (click commands, rich output)
- Core data models (Pydantic schemas)
- Logging infrastructure
- Basic unit test framework

**Verification**:
- `pytest tests/` passes
- `prompthdl --help` displays usage
- Config file loads correctly

### Phase 2: Offline LLM Integration (Week 1-2)
**Deliverables**:
- Ollama client integration
- Prompt engineering templates
- Code extraction from LLM responses
- Requirement parser (NLP extraction)
- File I/O for generated code

**Verification**:
- Generate simple Verilog module from prompt
- Save design + testbench files
- Unit tests with mocked Ollama responses

### Phase 3: Compilation & Simulation (Week 2)
**Deliverables**:
- Icarus Verilog wrapper (iverilog, vvp)
- Subprocess management with timeouts
- Error parsing from compiler output
- VCD file generation
- Basic simulation execution

**Verification**:
- Compile reference Verilog files
- Execute simulations successfully
- Generate VCD outputs
- Parse compilation errors correctly

### Phase 4: Verification & VCD Analysis (Week 2-3)
**Deliverables**:
- VCD parser integration (vcdvcd)
- Signal analysis algorithms
- Assertion extraction from logs
- GTKWave automation (optional display)
- Error classification engine

**Verification**:
- Parse reference VCD files
- Extract signal transitions
- Identify functional mismatches
- Classify error types

### Phase 5: Refinement Loop (Week 3)
**Deliverables**:
- Orchestrator pipeline implementation
- Retry strategy with escalation
- Error-driven prompt refinement
- Iteration state management
- OpenAI integration (online fallback)

**Verification**:
- End-to-end test with intentional errors
- Verify offline → online escalation
- Confirm max iteration limits
- Test convergence on known designs

### Phase 6: CLI Polish & Error Handling (Week 4)
**Deliverables**:
- Rich progress indicators
- Comprehensive error messages
- User consent for online API
- Configuration file support
- Example prompts and documentation

**Verification**:
- Full CLI workflow tests
- User acceptance testing
- Error scenario handling
- Performance benchmarks

## 6. Verification Approach

### 6.1 Unit Testing Strategy

**Test Framework**: pytest with fixtures

**Coverage Targets**:
- Parser: 90%+ coverage
- LLM interface: 85%+ (mock responses)
- Compiler/Simulator: 95%+ (subprocess mocking)
- VCD Parser: 90%+

**Key Test Cases**:
```python
# tests/test_parser.py
- test_extract_module_name()
- test_parse_port_definitions()
- test_validate_complete_requirements()
- test_classify_complexity()

# tests/test_llm.py
- test_offline_generation_mock()
- test_online_generation_mock()
- test_prompt_template_formatting()
- test_code_extraction()

# tests/test_compiler.py
- test_compile_success()
- test_compile_syntax_error()
- test_compile_timeout()
- test_error_parsing()

# tests/test_simulator.py
- test_simulation_success()
- test_vcd_generation()
- test_simulation_timeout()

# tests/test_verifier.py
- test_vcd_signal_parsing()
- test_assertion_extraction()
- test_error_classification()
```

### 6.2 Integration Testing

**End-to-End Tests**:
1. **Simple Counter**: Full workflow from prompt to verified code
2. **ALU with Errors**: Test refinement loop with intentional bugs
3. **UART Transmitter**: Complex design with timing requirements
4. **Offline Failure → Online Success**: Force offline failure scenario

**Test Command**:
```bash
pytest tests/ -v --cov=src/prompthdl --cov-report=html
```

### 6.3 Linting & Type Checking

**Commands**:
```bash
# Code formatting
black src/ tests/

# Linting
ruff check src/ tests/

# Type checking
mypy src/prompthdl
```

**Pre-commit Hooks** (optional):
```yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.0.0
    hooks: [id: black]
  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.0
    hooks: [id: ruff]
```

### 6.4 Acceptance Criteria

**Functional Requirements**:
- ✅ Generate valid Verilog for 10+ example prompts
- ✅ Compile successfully with Icarus Verilog
- ✅ Simulate and generate VCD files
- ✅ Detect and correct at least one type of error
- ✅ Escalate to online LLM when offline fails
- ✅ Complete workflow in < 5 minutes for moderate designs

**Non-Functional Requirements**:
- ✅ All unit tests pass
- ✅ Code coverage > 85%
- ✅ Type checking passes (mypy strict mode)
- ✅ Linting passes (ruff)
- ✅ CLI help text clear and comprehensive

## 7. Risk Mitigation

### 7.1 Technical Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Offline LLM poor quality | High | Use proven model (DeepSeek Coder), early online escalation |
| VCD parsing complexity | Medium | Use established library (vcdvcd), extensive testing |
| Icarus Verilog compatibility | Medium | Document version requirements, test on multiple versions |
| OpenAI API rate limits | Medium | Implement exponential backoff, user feedback |
| Large model memory usage | Low | Support quantized models, graceful fallback |

### 7.2 Dependency Management

**Critical External Tools**:
- Icarus Verilog: Check availability at startup, provide install instructions
- Ollama: Auto-install instructions, verify model availability
- GTKWave: Optional (programmatic VCD parsing fallback)

**Python Dependencies**:
- Pin versions in pyproject.toml
- Use virtual environments
- Regular dependency updates

## 8. Performance Considerations

### 8.1 Optimization Strategies

**LLM Inference**:
- Use quantized models (Q4_K_M) for speed
- Implement prompt caching for repeated refinements
- Limit max tokens to reduce latency

**Simulation**:
- Run simulations in isolated temp directories
- Clean up VCD files after analysis
- Implement parallel testbench execution (future)

**VCD Parsing**:
- Stream large VCD files instead of loading fully
- Cache parsed signal data
- Only analyze relevant time windows

### 8.2 Resource Constraints

**Memory**:
- Offline LLM: ~4-8GB RAM (DeepSeek Coder 6.7B)
- VCD parsing: <500MB for typical designs
- Total: 8GB+ RAM recommended

**Disk**:
- Model storage: ~4GB
- Temp files: ~100MB per iteration
- Auto-cleanup after completion

## 9. Security Considerations

### 9.1 API Key Management

```python
# Priority order for API key loading
1. Command-line argument: --openai-key
2. Environment variable: PROMPTHDL_OPENAI_KEY
3. Config file: prompthdl.config.json (warn user about plaintext)
4. Prompt user interactively (with option to save)
```

### 9.2 Code Sanitization

- Remove comments with potential sensitive info before sending to online API
- User consent prompt before first online API call
- Option to review code before transmission

### 9.3 Subprocess Safety

- Use subprocess timeout to prevent infinite loops
- Validate all file paths to prevent injection
- Sandboxed execution directories

## 10. Open Implementation Questions

**To be resolved during development**:

1. **Prompt Engineering**:
   - Optimal prompt structure for DeepSeek Coder vs GPT-4?
   - Include examples in prompts (few-shot) or rely on model training?

2. **Error Classification**:
   - Use regex patterns or LLM-based error interpretation?
   - Taxonomy: syntax/logic/timing or more granular?

3. **Testbench Strategy**:
   - Generate minimal testbenches or comprehensive test suites?
   - Use assertions ($assert) or self-checking with $display?

4. **VCD Analysis Depth**:
   - Analyze all signals or filter to module outputs only?
   - Implement timing violation detection for sequential logic?

5. **Offline Model Selection**:
   - DeepSeek Coder 6.7B vs CodeLlama 13B trade-offs?
   - Support model hot-swapping during execution?

**Resolution Approach**: Test multiple options in Phase 2-4, document findings, make data-driven decisions.

---

## 11. Development Milestones

| Milestone | Target | Success Criteria |
|-----------|--------|------------------|
| M1: Infrastructure | Week 1 | CLI functional, config loads, tests pass |
| M2: Basic Generation | Week 2 | Generate + save Verilog files offline |
| M3: Simulation | Week 2 | Compile + simulate simple designs |
| M4: Verification | Week 3 | Parse VCD, detect errors |
| M5: Refinement Loop | Week 3 | End-to-end with error correction |
| M6: Production Ready | Week 4 | All tests pass, documentation complete |

---

**Next Step**: Create detailed implementation plan breaking down each phase into specific tasks with file-level granularity.
