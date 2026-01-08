# Full SDD workflow

## Configuration
- **Artifacts Path**: {@artifacts_path} → `.zenflow/tasks/{task_id}`

---

## Workflow Steps

### [x] Step: Requirements
<!-- chat-id: d095eb52-5945-40fe-bba8-3f72c0a15b24 -->

Create a Product Requirements Document (PRD) based on the feature description.

1. Review existing codebase to understand current architecture and patterns
2. Analyze the feature definition and identify unclear aspects
3. Ask the user for clarifications on aspects that significantly impact scope or user experience
4. Make reasonable decisions for minor details based on context and conventions
5. If user can't clarify, make a decision, state the assumption, and continue

Save the PRD to `{@artifacts_path}/requirements.md`.

### [x] Step: Technical Specification
<!-- chat-id: 184833b2-648c-4ba1-af2a-bfd4b3d8d551 -->

Create a technical specification based on the PRD in `{@artifacts_path}/requirements.md`.

1. Review existing codebase architecture and identify reusable components
2. Define the implementation approach

Save to `{@artifacts_path}/spec.md` with:
- Technical context (language, dependencies)
- Implementation approach referencing existing code patterns
- Source code structure changes
- Data model / API / interface changes
- Delivery phases (incremental, testable milestones)
- Verification approach using project lint/test commands

### [x] Step: Planning
<!-- chat-id: c0ce8182-93b7-4387-8109-082d886e4ea0 -->

Create a detailed implementation plan based on `{@artifacts_path}/spec.md`.

1. Break down the work into concrete tasks
2. Each task should reference relevant contracts and include verification steps
3. Replace the Implementation step below with the planned tasks

Rule of thumb for step size: each step should represent a coherent unit of work (e.g., implement a component, add an API endpoint, write tests for a module). Avoid steps that are too granular (single function) or too broad (entire feature).

If the feature is trivial and doesn't warrant full specification, update this workflow to remove unnecessary steps and explain the reasoning to the user.

Save to `{@artifacts_path}/plan.md`.

---

## Implementation Tasks

### [x] Phase 1: Core Infrastructure
<!-- chat-id: 4be2bc7d-714d-44d1-8690-716597e8c22e -->

#### [x] Task 1.1: Project Structure Setup
**Files**: `pyproject.toml`, directory structure, `.gitignore`, `README.md`
- Create project root directory structure following spec.md layout
- Initialize pyproject.toml with dependencies (click, rich, pydantic, ollama-python, openai, vcdvcd, python-dotenv)
- Create all module directories (cli/, core/, parser/, llm/, verilog/, simulation/, utils/)
- Add `.gitignore` for Python, temp files, VCD files, generated Verilog
- Create basic README.md with setup instructions
- Add `.env.example` and `prompthdl.config.json.example`

**Verification**: Directory structure matches spec, `pip install -e .` succeeds

#### [x] Task 1.2: Configuration Management
**Files**: `src/prompthdl/core/config.py`, `src/prompthdl/core/__init__.py`
- Implement `PromptHDLConfig` Pydantic model per spec
- Add config file loading (JSON)
- Add environment variable loading (.env support)
- Implement priority order: CLI args → env vars → config file → defaults
- Add config validation

**Verification**: Unit test config loading from multiple sources

#### [x] Task 1.3: Core Data Models
**Files**: `src/prompthdl/core/models.py`
- Implement `RequirementSpec` model
- Implement `CodeArtifact` model
- Implement `CompilationResult` model
- Implement `SimulationResult` model
- Implement `VerificationResult` model
- Implement `IterationState` model

**Verification**: Unit tests for model validation, serialization

#### [x] Task 1.4: CLI Framework
**Files**: `src/prompthdl/cli/commands.py`, `src/prompthdl/cli/output.py`, `src/prompthdl/__main__.py`
- Implement Click CLI with main command
- Add command-line arguments (prompt, --input, --output, --verbose, --openai-key, etc.)
- Implement Rich console output formatting
- Add progress indicators using Rich
- Implement help text and usage examples

**Verification**: `prompthdl --help` displays correctly, basic command parsing works

#### [x] Task 1.5: Logging & Error Handling
**Files**: `src/prompthdl/utils/logger.py`, `src/prompthdl/utils/errors.py`
- Configure structured logging (file + console)
- Implement custom exception classes (CompilationError, SimulationError, LLMError, etc.)
- Add error message formatting
- Implement verbose/quiet logging modes

**Verification**: Logging works in different modes, exceptions are properly formatted

#### [x] Task 1.6: File I/O Utilities
**Files**: `src/prompthdl/utils/files.py`
- Implement file reading/writing utilities
- Add temp directory management
- Implement output directory creation
- Add file cleanup utilities

**Verification**: Unit tests for file operations

#### [x] Task 1.7: Test Framework Setup
**Files**: `tests/conftest.py`, `tests/__init__.py`, `pytest.ini`
- Configure pytest with fixtures
- Add test directory structure
- Create sample fixtures (prompts, reference Verilog)
- Setup coverage configuration

**Verification**: `pytest tests/` runs successfully (even if no tests yet)

---

### [x] Phase 2: Offline LLM Integration
<!-- chat-id: a5c9c18e-e803-4180-8b99-5a82ac3553d7 -->

#### [x] Task 2.1: LLM Base Interface
**Files**: `src/prompthdl/llm/base.py`
- Implement abstract `LLMInterface` class
- Define `generate_code()` method signature
- Define `refine_code()` method signature

**Verification**: Interface compiles, can be subclassed

#### [x] Task 2.2: Prompt Templates
**Files**: `src/prompthdl/llm/prompts.py`
- Implement system prompt template
- Implement initial generation prompt template
- Implement refinement prompt template
- Add template variable substitution
- Add prompt optimization for Verilog generation

**Verification**: Templates render correctly with sample data

#### [x] Task 2.3: Ollama Client Integration
**Files**: `src/prompthdl/llm/offline.py`
- Implement `OfflineLLM` class extending `LLMInterface`
- Integrate ollama-python library
- Implement `generate_code()` with DeepSeek Coder
- Implement `refine_code()` method
- Add code extraction from LLM response (parsing between code blocks)
- Handle timeouts and errors

**Verification**: Mock test generates Verilog code from prompt

#### [x] Task 2.4: Requirement Parser
**Files**: `src/prompthdl/parser/nlp_parser.py`, `src/prompthdl/parser/validator.py`
- Implement NLP parsing to extract module specs from natural language
- Extract module name, ports, functionality
- Classify design complexity (simple/moderate/complex)
- Implement requirement validation
- Handle various input formats

**Verification**: Parse 5+ example prompts successfully, extract correct specs

#### [x] Task 2.5: Code File Generation
**Files**: `src/prompthdl/llm/code_writer.py`
- Parse LLM response into design and testbench code
- Save design file (`<module_name>.v`)
- Save testbench file (`<module_name>_tb.v`)
- Handle malformed responses

**Verification**: Generate and save files for sample prompts

#### [x] Task 2.6: Unit Tests for LLM Module
**Files**: `tests/test_parser.py`, `tests/test_llm.py`
- Test requirement parsing
- Test prompt template rendering
- Test code extraction from LLM responses
- Test file saving
- Mock Ollama responses

**Verification**: `pytest tests/test_parser.py tests/test_llm.py` passes

---

### [x] Phase 3: Compilation & Simulation
<!-- chat-id: dfb7152f-d77f-4dcc-bdd2-204478c33b81 -->

#### [x] Task 3.1: Icarus Verilog Compiler Wrapper
**Files**: `src/prompthdl/verilog/compiler.py`
- Implement iverilog subprocess wrapper
- Add compilation command builder
- Implement error parsing from stderr
- Extract line numbers and error types
- Handle compilation timeouts
- Return `CompilationResult` model

**Verification**: Compile reference Verilog files successfully, parse errors correctly

#### [x] Task 3.2: VVP Simulator Wrapper
**Files**: `src/prompthdl/verilog/simulator.py`
- Implement vvp subprocess wrapper
- Execute compiled simulations
- Capture stdout/stderr
- Generate VCD files
- Implement timeout handling (60s default)
- Return `SimulationResult` model

**Verification**: Simulate reference designs, generate VCD files

#### [x] Task 3.3: Verilog Code Validator
**Files**: `src/prompthdl/verilog/validator.py`
- Basic syntax validation before compilation
- Check for required testbench elements ($dumpfile, $dumpvars)
- Validate module declarations

**Verification**: Detect common syntax errors before compilation

#### [x] Task 3.4: Testbench Templates
**Files**: `src/prompthdl/verilog/templates.py`
- Create testbench skeleton templates
- Add VCD generation boilerplate
- Implement assertion patterns
- Add clock generation utilities

**Verification**: Templates render valid testbench code

#### [x] Task 3.5: Unit Tests for Compilation/Simulation
**Files**: `tests/test_compiler.py`, `tests/test_simulator.py`, `tests/fixtures/reference_designs/`
- Test successful compilation
- Test syntax error detection
- Test simulation execution
- Test VCD generation
- Test timeout handling
- Add reference Verilog files for testing

**Verification**: `pytest tests/test_compiler.py tests/test_simulator.py` passes

---

### [x] Phase 4: Verification & VCD Analysis
<!-- chat-id: 752b8dd3-57de-4880-a741-32f9ec816ba6 -->

#### [x] Task 4.1: VCD Parser Integration
**Files**: `src/prompthdl/simulation/vcd_parser.py`
- Integrate vcdvcd library
- Parse VCD files
- Extract signal lists and hierarchies
- Extract signal value changes over time
- Implement time window filtering

**Verification**: Parse reference VCD files, extract signals correctly

#### [x] Task 4.2: Signal Analysis Engine
**Files**: `src/prompthdl/simulation/verifier.py`
- Analyze signal transitions
- Detect expected vs actual behavior patterns
- Extract timing information
- Identify functional mismatches
- Generate signal summaries

**Verification**: Analyze known-good and known-bad VCD files, detect issues

#### [x] Task 4.3: Assertion Extraction
**Files**: Update `src/prompthdl/simulation/verifier.py`
- Parse simulation logs for assertion results
- Extract pass/fail status
- Identify test names from testbench output
- Build assertion results dictionary

**Verification**: Parse sample simulation logs correctly

#### [x] Task 4.4: Error Classification
**Files**: `src/prompthdl/utils/errors.py`, update `src/prompthdl/simulation/verifier.py`
- Classify errors: syntax, logic, timing, incomplete
- Generate specific error descriptions
- Create actionable suggestions for LLM refinement
- Build error context for feedback

**Verification**: Classify known error types correctly

#### [x] Task 4.5: GTKWave Integration (Optional)
**Files**: `src/prompthdl/simulation/gtkwave.py`
- Implement GTKWave launcher (optional viewing)
- Auto-open VCD files when --show-waveform flag set
- Handle GTKWave not installed gracefully

**Verification**: Launch GTKWave with sample VCD (manual test)

#### [x] Task 4.6: Verification Result Generation
**Files**: Update `src/prompthdl/simulation/verifier.py`
- Combine VCD analysis + assertion results
- Generate `VerificationResult` model
- Create human-readable summaries
- Format results for CLI display

**Verification**: Generate verification results for sample simulations

#### [x] Task 4.7: Unit Tests for Verification
**Files**: `tests/test_verifier.py`, `tests/fixtures/reference_vcds/`
- Test VCD parsing
- Test signal analysis
- Test assertion extraction
- Test error classification
- Add reference VCD files

**Verification**: `pytest tests/test_verifier.py` passes

---

### [x] Phase 5: Refinement Loop & Online LLM
<!-- chat-id: 99cc74ec-2832-4faf-a749-1785b2b4b8e5 -->

#### [x] Task 5.1: OpenAI Client Integration
**Files**: `src/prompthdl/llm/online.py`
- Implement `OnlineLLM` class extending `LLMInterface`
- Integrate OpenAI Python SDK
- Implement `generate_code()` with GPT-4
- Implement `refine_code()` method
- Add API key management
- Handle rate limiting and errors
- Add user consent mechanism

**Verification**: Mock test with OpenAI API (or use actual API with test key)

#### [x] Task 5.2: Retry Strategy Implementation
**Files**: `src/prompthdl/llm/strategy.py`
- Implement escalation logic (offline attempts → online)
- Track iteration count
- Manage mode switching (offline/online)
- Implement max iteration limits (5)
- Add history tracking

**Verification**: Test escalation logic with mock failures

#### [x] Task 5.3: Orchestrator Engine
**Files**: `src/prompthdl/core/orchestrator.py`
- Implement main pipeline coordinator
- Integrate all components: Parser → LLM → Compile → Simulate → Verify
- Implement feedback loop
- Add iteration state management
- Coordinate retry strategy
- Handle success/failure conditions

**Verification**: End-to-end mock test with orchestrator

#### [x] Task 5.4: Error-Driven Refinement
**Files**: Update `src/prompthdl/llm/prompts.py`, `src/prompthdl/core/orchestrator.py`
- Build refinement prompts from error feedback
- Include error context in retry attempts
- Implement progressive refinement (fix critical first)
- Track error history across iterations

**Verification**: Test refinement with known errors

#### [x] Task 5.5: Integration Tests
**Files**: `tests/test_integration.py`, `tests/fixtures/sample_prompts.txt`
- End-to-end test: simple counter design
- Test with intentional errors (refinement loop)
- Test offline → online escalation
- Test max iterations reached
- Add comprehensive sample prompts

**Verification**: `pytest tests/test_integration.py` passes

---

### [x] Phase 6: CLI Polish & Production Readiness
<!-- chat-id: a5a1f349-f426-4517-aceb-11353f593cff -->

#### [x] Task 6.1: Rich CLI Output Enhancement
**Files**: Update `src/prompthdl/cli/output.py`, `src/prompthdl/core/orchestrator.py`
- Add colored output for different stages
- Implement progress bars for long operations
- Add status indicators (✓, ✗, ⚠)
- Display simulation results in formatted tables
- Show signal analysis summaries
- Add verbose mode output

**Verification**: Manual CLI testing with various prompts

#### [x] Task 6.2: User Consent & Privacy
**Files**: Update `src/prompthdl/llm/online.py`, `src/prompthdl/cli/commands.py`
- Implement consent prompt before online API usage
- Add --allow-online flag
- Display what will be sent to API
- Option to review code before transmission
- Add privacy notices

**Verification**: Test consent flow

#### [x] Task 6.3: Configuration File Support
**Files**: Update `src/prompthdl/core/config.py`, `src/prompthdl/cli/commands.py`
- Implement --config flag
- Load prompthdl.config.json from working directory
- Merge CLI args with config file
- Add config validation errors

**Verification**: Test config loading from file

#### [x] Task 6.4: Error Messages & Help Text
**Files**: Update `src/prompthdl/cli/commands.py`, all error handlers
- Improve error messages with actionable suggestions
- Add detailed --help text
- Create usage examples
- Add troubleshooting tips for common errors
- Improve dependency check messages

**Verification**: Review all error paths, ensure helpful messages

#### [x] Task 6.5: Example Prompts & Documentation
**Files**: `examples/simple_counter.txt`, `examples/alu_8bit.txt`, `examples/uart_tx.txt`
- Create 10+ example prompt files
- Cover simple to complex designs
- Add inline comments explaining requirements
- Create examples directory

**Verification**: Test all examples successfully generate code

#### [x] Task 6.6: Dependency Checking
**Files**: `src/prompthdl/utils/dependencies.py`, update `src/prompthdl/cli/commands.py`
- Check for iverilog at startup
- Check for vvp at startup
- Check for Ollama running
- Check for model availability (deepseek-coder)
- Provide install instructions on missing dependencies
- Add --check-deps command

**Verification**: Test with missing dependencies, verify helpful messages

#### [x] Task 6.7: Final Testing & Quality Assurance
**Files**: All test files
- Run full test suite: `pytest tests/ -v --cov=src/prompthdl`
- Ensure code coverage > 85%
- Run type checking: `mypy src/prompthdl`
- Run linting: `ruff check src/ tests/`
- Run formatting: `black src/ tests/ --check`
- Performance testing with complex designs

**Verification**: All checks pass, coverage meets target

#### [x] Task 6.8: Documentation Finalization
**Files**: `README.md`, `INSTALL.md`, `USAGE.md`
- Complete README with installation, usage, examples
- Add architecture diagram
- Document configuration options
- Add troubleshooting section
- Create quick start guide

**Verification**: Documentation is clear and comprehensive

---

## Verification Summary

After completing all tasks, verify:
- [ ] All unit tests pass: `pytest tests/`
- [ ] Code coverage > 85%: `pytest --cov=src/prompthdl --cov-report=html`
- [ ] Type checking passes: `mypy src/prompthdl`
- [ ] Linting passes: `ruff check src/ tests/`
- [ ] Formatting correct: `black src/ tests/ --check`
- [ ] CLI functional: `prompthdl --help`
- [ ] End-to-end test: Generate valid Verilog from 10+ example prompts
- [ ] Offline LLM works: Complete workflow without internet
- [ ] Online fallback works: Test escalation with --openai-key
- [ ] Simulation successful: All generated testbenches simulate correctly
- [ ] Error correction: At least one refinement loop completes successfully
