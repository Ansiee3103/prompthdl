import shutil
import subprocess
from pathlib import Path

from prompthdl.utils.errors import SimulationError
from prompthdl.utils.logger import get_logger

logger = get_logger(__name__)


class GTKWave:
    @staticmethod
    def is_available() -> bool:
        return shutil.which("gtkwave") is not None

    @staticmethod
    def open_vcd(vcd_file: Path, save_file: Path | None = None) -> None:
        if not GTKWave.is_available():
            logger.warning(
                "GTKWave not found in PATH. Install GTKWave to view waveforms visually."
            )
            raise SimulationError(
                "GTKWave is not installed or not in PATH. "
                "Please install GTKWave to view waveforms."
            )

        if not vcd_file.exists():
            raise SimulationError(f"VCD file not found: {vcd_file}")

        try:
            cmd = ["gtkwave", str(vcd_file)]
            if save_file and save_file.exists():
                cmd.append(str(save_file))

            logger.info(f"Opening GTKWave with VCD file: {vcd_file}")
            subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info("GTKWave launched successfully")
        except Exception as e:
            logger.error(f"Failed to launch GTKWave: {e}")
            raise SimulationError(f"Failed to launch GTKWave: {e}")

    @staticmethod
    def create_save_file(vcd_file: Path, signals: list[str], output_file: Path) -> None:
        try:
            with open(output_file, "w") as f:
                f.write("[*]\n")
                f.write(f"[dumpfile] \"{vcd_file}\"\n")
                f.write("[timestart] 0\n")
                f.write("[size] 1600 900\n")
                f.write("[pos] 100 100\n")

                if signals:
                    f.write("[sst_width] 250\n")
                    f.write("[signals_width] 200\n")
                    f.write("[sst_expanded] 1\n")
                    for signal in signals:
                        f.write(f"{signal}\n")

            logger.info(f"GTKWave save file created: {output_file}")
        except Exception as e:
            logger.error(f"Failed to create GTKWave save file: {e}")
            raise SimulationError(f"Failed to create GTKWave save file: {e}")
