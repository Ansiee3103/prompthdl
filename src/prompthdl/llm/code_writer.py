from pathlib import Path
from typing import Optional

from ..core.models import CodeArtifact, RequirementSpec
from ..utils.errors import FileIOError
from ..utils.logger import get_logger

logger = get_logger(__name__)


class CodeWriter:
    @staticmethod
    def save_code_files(
        code_artifact: CodeArtifact,
        requirement_spec: RequirementSpec,
        output_dir: Path,
    ) -> CodeArtifact:
        logger.info(
            f"Saving code files to {output_dir} for module {requirement_spec.module_name}"
        )

        try:
            output_dir.mkdir(parents=True, exist_ok=True)

            design_file = output_dir / f"{requirement_spec.module_name}.v"
            testbench_file = output_dir / f"{requirement_spec.module_name}_tb.v"

            CodeWriter._write_file(design_file, code_artifact.design_code)
            logger.info(f"Saved design file: {design_file}")

            CodeWriter._write_file(testbench_file, code_artifact.testbench_code)
            logger.info(f"Saved testbench file: {testbench_file}")

            code_artifact.design_file = design_file
            code_artifact.testbench_file = testbench_file

            return code_artifact

        except Exception as e:
            logger.error(f"Failed to save code files: {e}")
            raise FileIOError(f"Failed to save code files: {e}") from e

    @staticmethod
    def _write_file(file_path: Path, content: str) -> None:
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception as e:
            raise FileIOError(f"Failed to write file {file_path}: {e}") from e

    @staticmethod
    def read_code_files(
        design_file: Path,
        testbench_file: Path,
    ) -> tuple[str, str]:
        logger.info(
            f"Reading code files: {design_file} and {testbench_file}"
        )

        try:
            design_code = CodeWriter._read_file(design_file)
            testbench_code = CodeWriter._read_file(testbench_file)

            return design_code, testbench_code

        except Exception as e:
            logger.error(f"Failed to read code files: {e}")
            raise FileIOError(f"Failed to read code files: {e}") from e

    @staticmethod
    def _read_file(file_path: Path) -> str:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            raise FileIOError(f"Failed to read file {file_path}: {e}") from e
