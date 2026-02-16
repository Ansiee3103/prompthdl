import re
import subprocess
import time
from pathlib import Path
from typing import Optional

from ..core.models import CompilationResult
from ..utils.errors import CompilationError


class VerilogCompiler:
    def __init__(self, compiler_path: str = "iverilog", timeout: int = 30):
        self.compiler_path = compiler_path
        self.timeout = timeout

    def _check_compiler_available(self) -> bool:
        try:
            result = subprocess.run(
                [self.compiler_path, "-V"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _parse_errors(self, stderr: str) -> tuple[list[str], list[str]]:
        errors = []
        warnings = []

        for line in stderr.splitlines():
            line = line.strip()
            if not line:
                continue

            if "error:" in line.lower():
                errors.append(line)
            elif "warning:" in line.lower():
                warnings.append(line)
            elif re.search(r":\d+:", line):
                if "syntax error" in line.lower():
                    errors.append(line)
                else:
                    errors.append(line)

        return errors, warnings

    def compile(
        self,
        design_file: Path,
        testbench_file: Optional[Path] = None,
        output_file: Optional[Path] = None,
    ) -> CompilationResult:
        if not self._check_compiler_available():
            raise CompilationError(
                f"Compiler '{self.compiler_path}' not found. "
                "Please install Icarus Verilog (iverilog)."
            )

        if not design_file.exists():
            raise CompilationError(f"Design file not found: {design_file}")

        if testbench_file and not testbench_file.exists():
            raise CompilationError(f"Testbench file not found: {testbench_file}")

        if output_file is None:
            output_file = design_file.parent / f"{design_file.stem}.vvp"

        cmd = [self.compiler_path, "-I", str(design_file.parent), "-o", str(output_file)]

        if testbench_file:
            cmd.extend([str(testbench_file), str(design_file)])
        else:
            cmd.append(str(design_file))

        start_time = time.time()

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )

            compilation_time = time.time() - start_time
            errors, warnings = self._parse_errors(result.stderr)

            success = result.returncode == 0 and len(errors) == 0

            return CompilationResult(
                success=success,
                output_file=output_file if success else None,
                stdout=result.stdout,
                stderr=result.stderr,
                errors=errors,
                warnings=warnings,
                exit_code=result.returncode,
                compilation_time=compilation_time,
            )

        except subprocess.TimeoutExpired:
            compilation_time = time.time() - start_time
            return CompilationResult(
                success=False,
                output_file=None,
                stdout="",
                stderr=f"Compilation timed out after {self.timeout} seconds",
                errors=[f"Compilation timeout ({self.timeout}s exceeded)"],
                warnings=[],
                exit_code=-1,
                compilation_time=compilation_time,
            )

        except Exception as e:
            compilation_time = time.time() - start_time
            return CompilationResult(
                success=False,
                output_file=None,
                stdout="",
                stderr=str(e),
                errors=[f"Compilation failed: {str(e)}"],
                warnings=[],
                exit_code=-1,
                compilation_time=compilation_time,
            )
