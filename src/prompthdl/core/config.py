import json
import os
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class PromptHDLConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PROMPTHDL_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    offline_model: str = Field(
        default="deepseek-coder",
        description="Ollama model name for offline code generation",
    )
    online_model: str = Field(
        default="gpt-4",
        description="OpenAI model name for online refinement",
    )
    ollama_host: str = Field(
        default="http://localhost:11434",
        description="Ollama server URL",
    )
    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API key",
        alias="OPENAI_API_KEY",
    )
    max_iterations: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Maximum refinement iterations",
    )
    simulation_timeout: int = Field(
        default=60,
        ge=10,
        le=600,
        description="Simulation timeout in seconds",
    )
    output_dir: str = Field(
        default="./output",
        description="Output directory for generated files",
    )
    verbose: bool = Field(
        default=False,
        description="Enable verbose logging",
    )
    auto_open_waveform: bool = Field(
        default=False,
        description="Automatically open GTKWave after simulation",
    )
    allow_online: bool = Field(
        default=False,
        description="Allow online LLM usage for refinement",
    )

    @field_validator("output_dir")
    @classmethod
    def validate_output_dir(cls, v: str) -> str:
        return str(Path(v).resolve())

    @field_validator("max_iterations")
    @classmethod
    def validate_max_iterations(cls, v: int) -> int:
        if v < 1 or v > 10:
            raise ValueError("max_iterations must be between 1 and 10")
        return v

    @field_validator("simulation_timeout")
    @classmethod
    def validate_simulation_timeout(cls, v: int) -> int:
        if v < 10 or v > 600:
            raise ValueError("simulation_timeout must be between 10 and 600 seconds")
        return v

    def ensure_output_dir(self) -> Path:
        output_path = Path(self.output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        return output_path


def load_config(
    config_file: Optional[str] = None,
    cli_overrides: Optional[dict] = None,
) -> PromptHDLConfig:
    config_data = {}

    if config_file and Path(config_file).exists():
        with open(config_file, "r", encoding="utf-8") as f:
            config_data = json.load(f)
    elif Path("prompthdl.config.json").exists():
        with open("prompthdl.config.json", "r", encoding="utf-8") as f:
            config_data = json.load(f)

    if cli_overrides:
        config_data.update({k: v for k, v in cli_overrides.items() if v is not None})

    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key and "openai_api_key" not in config_data:
        config_data["openai_api_key"] = openai_key

    return PromptHDLConfig(**config_data)


def validate_dependencies(config: PromptHDLConfig) -> list[str]:
    missing = []

    import shutil

    if not shutil.which("iverilog"):
        missing.append("iverilog (Icarus Verilog)")

    if not shutil.which("vvp"):
        missing.append("vvp (Icarus Verilog runtime)")

    if config.auto_open_waveform and not shutil.which("gtkwave"):
        missing.append("gtkwave (waveform viewer - optional)")

    return missing
