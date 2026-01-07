from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field


class DesignComplexity(str, Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"


class ErrorType(str, Enum):
    SYNTAX = "syntax"
    COMPILATION = "compilation"
    LOGIC = "logic"
    TIMING = "timing"
    INCOMPLETE = "incomplete"
    UNKNOWN = "unknown"


class LLMMode(str, Enum):
    OFFLINE = "offline"
    ONLINE = "online"


class PortDirection(str, Enum):
    INPUT = "input"
    OUTPUT = "output"
    INOUT = "inout"


class Port(BaseModel):
    name: str
    direction: PortDirection
    width: int = 1
    description: Optional[str] = None


class RequirementSpec(BaseModel):
    prompt: str = Field(description="Original natural language prompt")
    module_name: str = Field(description="Extracted module name")
    ports: list[Port] = Field(default_factory=list, description="Module ports")
    functionality: str = Field(description="Extracted functionality description")
    complexity: DesignComplexity = Field(
        default=DesignComplexity.SIMPLE,
        description="Estimated design complexity",
    )
    additional_requirements: list[str] = Field(
        default_factory=list,
        description="Additional extracted requirements",
    )
    timestamp: datetime = Field(default_factory=datetime.now)


class CodeArtifact(BaseModel):
    design_code: str = Field(description="Generated Verilog design code")
    testbench_code: str = Field(description="Generated testbench code")
    design_file: Optional[Path] = Field(
        default=None,
        description="Path to saved design file",
    )
    testbench_file: Optional[Path] = Field(
        default=None,
        description="Path to saved testbench file",
    )
    llm_mode: LLMMode = Field(description="LLM mode used for generation")
    generation_time: float = Field(description="Time taken to generate code in seconds")
    timestamp: datetime = Field(default_factory=datetime.now)


class CompilationResult(BaseModel):
    success: bool = Field(description="Compilation success status")
    output_file: Optional[Path] = Field(
        default=None,
        description="Path to compiled output (.vvp file)",
    )
    stdout: str = Field(default="", description="Compiler stdout")
    stderr: str = Field(default="", description="Compiler stderr")
    errors: list[str] = Field(default_factory=list, description="Compilation errors")
    warnings: list[str] = Field(default_factory=list, description="Compilation warnings")
    exit_code: int = Field(description="Compiler exit code")
    compilation_time: float = Field(description="Compilation time in seconds")
    timestamp: datetime = Field(default_factory=datetime.now)


class SimulationResult(BaseModel):
    success: bool = Field(description="Simulation success status")
    vcd_file: Optional[Path] = Field(
        default=None,
        description="Path to VCD waveform file",
    )
    stdout: str = Field(default="", description="Simulation stdout")
    stderr: str = Field(default="", description="Simulation stderr")
    exit_code: int = Field(description="Simulation exit code")
    simulation_time: float = Field(description="Simulation time in seconds")
    timeout: bool = Field(default=False, description="Whether simulation timed out")
    timestamp: datetime = Field(default_factory=datetime.now)


class SignalAnalysis(BaseModel):
    signal_name: str
    transitions: int = Field(description="Number of signal transitions")
    initial_value: Optional[str] = None
    final_value: Optional[str] = None
    values: list[Any] = Field(default_factory=list, description="Signal values over time")
    issues: list[str] = Field(
        default_factory=list,
        description="Detected issues with this signal",
    )


class VerificationResult(BaseModel):
    passed: bool = Field(description="Overall verification pass/fail")
    compilation: Optional[CompilationResult] = None
    simulation: Optional[SimulationResult] = None
    signal_analyses: list[SignalAnalysis] = Field(
        default_factory=list,
        description="Analysis of signals from VCD",
    )
    assertions_passed: int = Field(default=0, description="Number of assertions passed")
    assertions_failed: int = Field(default=0, description="Number of assertions failed")
    error_type: Optional[ErrorType] = Field(
        default=None,
        description="Classified error type if verification failed",
    )
    error_messages: list[str] = Field(
        default_factory=list,
        description="Specific error messages",
    )
    suggestions: list[str] = Field(
        default_factory=list,
        description="Suggestions for fixing errors",
    )
    timestamp: datetime = Field(default_factory=datetime.now)


class IterationState(BaseModel):
    iteration: int = Field(description="Current iteration number")
    requirement_spec: RequirementSpec
    code_artifact: Optional[CodeArtifact] = None
    verification_result: Optional[VerificationResult] = None
    llm_mode: LLMMode = Field(description="LLM mode for this iteration")
    refinement_prompt: Optional[str] = Field(
        default=None,
        description="Refinement prompt based on previous errors",
    )
    success: bool = Field(default=False, description="Whether this iteration succeeded")
    timestamp: datetime = Field(default_factory=datetime.now)


class PipelineResult(BaseModel):
    final_success: bool = Field(description="Whether pipeline completed successfully")
    requirement_spec: RequirementSpec
    iterations: list[IterationState] = Field(
        default_factory=list,
        description="All iteration states",
    )
    final_code: Optional[CodeArtifact] = None
    final_verification: Optional[VerificationResult] = None
    total_time: float = Field(description="Total pipeline execution time in seconds")
    error_summary: Optional[str] = Field(
        default=None,
        description="Summary of errors if pipeline failed",
    )
    timestamp: datetime = Field(default_factory=datetime.now)
