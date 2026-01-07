import json
from pathlib import Path

import pytest

from prompthdl.core.config import PromptHDLConfig, load_config


def test_default_config():
    """Test default configuration values"""
    config = PromptHDLConfig()
    assert config.offline_model == "deepseek-coder"
    assert config.online_model == "gpt-4"
    assert config.max_iterations == 5
    assert config.simulation_timeout == 60
    assert config.verbose is False
    assert config.allow_online is False


def test_config_validation():
    """Test configuration validation"""
    with pytest.raises(ValueError):
        PromptHDLConfig(max_iterations=0)

    with pytest.raises(ValueError):
        PromptHDLConfig(max_iterations=11)

    with pytest.raises(ValueError):
        PromptHDLConfig(simulation_timeout=5)

    with pytest.raises(ValueError):
        PromptHDLConfig(simulation_timeout=700)


def test_config_from_dict():
    """Test configuration from dictionary"""
    config_dict = {
        "offline_model": "test-model",
        "max_iterations": 3,
        "verbose": True,
    }
    config = PromptHDLConfig(**config_dict)
    assert config.offline_model == "test-model"
    assert config.max_iterations == 3
    assert config.verbose is True


def test_load_config_from_file(temp_dir: Path):
    """Test loading configuration from file"""
    config_file = temp_dir / "test_config.json"
    config_data = {
        "offline_model": "custom-model",
        "max_iterations": 4,
        "output_dir": str(temp_dir / "output"),
    }

    config_file.write_text(json.dumps(config_data), encoding="utf-8")

    config = load_config(str(config_file))
    assert config.offline_model == "custom-model"
    assert config.max_iterations == 4


def test_load_config_with_cli_overrides(temp_dir: Path):
    """Test CLI overrides take precedence"""
    config_file = temp_dir / "test_config.json"
    config_data = {"max_iterations": 3, "verbose": False}
    config_file.write_text(json.dumps(config_data), encoding="utf-8")

    cli_overrides = {"max_iterations": 5, "verbose": True}

    config = load_config(str(config_file), cli_overrides)
    assert config.max_iterations == 5
    assert config.verbose is True


def test_ensure_output_dir(temp_dir: Path):
    """Test output directory creation"""
    config = PromptHDLConfig(output_dir=str(temp_dir / "test_output"))
    output_path = config.ensure_output_dir()

    assert output_path.exists()
    assert output_path.is_dir()
