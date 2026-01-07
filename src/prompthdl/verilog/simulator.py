import subprocess
import time
from pathlib import Path
from typing import Optional

from ..core.models import SimulationResult
from ..utils.errors import SimulationError


class VerilogSimulator:
    def __init__(self, simulator_path: str = "vvp", timeout: int = 60):
        self.simulator_path = simulator_path
        self.timeout = timeout

    def _check_simulator_available(self) -> bool:
        try:
            result = subprocess.run(
                [self.simulator_path, "-V"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _extract_vcd_file(self, stdout: str, stderr: str, working_dir: Path) -> Optional[Path]:
        combined_output = stdout + "\n" + stderr

        for line in combined_output.splitlines():
            if "VCD info: dumpfile" in line or "dumpfile" in line.lower():
                parts = line.split()
                for part in parts:
                    if part.endswith(".vcd"):
                        vcd_path = working_dir / part
                        if vcd_path.exists():
                            return vcd_path

        vcd_candidates = list(working_dir.glob("*.vcd"))
        if vcd_candidates:
            return max(vcd_candidates, key=lambda p: p.stat().st_mtime)

        return None

    def simulate(
        self,
        compiled_file: Path,
        vcd_output: Optional[Path] = None,
    ) -> SimulationResult:
        if not self._check_simulator_available():
            raise SimulationError(
                f"Simulator '{self.simulator_path}' not found. "
                "Please install Icarus Verilog (vvp)."
            )

        if not compiled_file.exists():
            raise SimulationError(f"Compiled file not found: {compiled_file}")

        cmd = [self.simulator_path, str(compiled_file)]

        start_time = time.time()

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=str(compiled_file.parent),
            )

            simulation_time = time.time() - start_time

            detected_vcd = self._extract_vcd_file(
                result.stdout,
                result.stderr,
                compiled_file.parent,
            )

            if vcd_output and detected_vcd:
                detected_vcd.rename(vcd_output)
                detected_vcd = vcd_output

            success = result.returncode == 0

            return SimulationResult(
                success=success,
                vcd_file=detected_vcd,
                stdout=result.stdout,
                stderr=result.stderr,
                exit_code=result.returncode,
                simulation_time=simulation_time,
                timeout=False,
            )

        except subprocess.TimeoutExpired as e:
            simulation_time = time.time() - start_time
            stdout = e.stdout.decode() if e.stdout else ""
            stderr = e.stderr.decode() if e.stderr else ""

            return SimulationResult(
                success=False,
                vcd_file=None,
                stdout=stdout,
                stderr=stderr + f"\nSimulation timed out after {self.timeout} seconds",
                exit_code=-1,
                simulation_time=simulation_time,
                timeout=True,
            )

        except Exception as e:
            simulation_time = time.time() - start_time
            return SimulationResult(
                success=False,
                vcd_file=None,
                stdout="",
                stderr=str(e),
                exit_code=-1,
                simulation_time=simulation_time,
                timeout=False,
            )
