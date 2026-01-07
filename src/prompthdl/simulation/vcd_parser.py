from pathlib import Path
from typing import Any, Optional

from vcdvcd import VCDVCD

from prompthdl.core.models import SignalAnalysis
from prompthdl.utils.errors import SimulationError
from prompthdl.utils.logger import get_logger

logger = get_logger(__name__)


class VCDParser:
    def __init__(self, vcd_file: Path):
        self.vcd_file = vcd_file
        self.vcd: Optional[VCDVCD] = None
        self._load_vcd()

    def _load_vcd(self) -> None:
        try:
            if not self.vcd_file.exists():
                raise SimulationError(f"VCD file not found: {self.vcd_file}")

            logger.info(f"Loading VCD file: {self.vcd_file}")
            self.vcd = VCDVCD(str(self.vcd_file))
            logger.info(f"VCD file loaded successfully: {len(self.get_signals())} signals found")
        except Exception as e:
            raise SimulationError(f"Failed to parse VCD file: {e}")

    def get_signals(self) -> list[str]:
        if not self.vcd:
            return []
        return list(self.vcd.references_to_ids.keys())

    def get_signal_hierarchy(self) -> dict[str, list[str]]:
        if not self.vcd:
            return {}

        hierarchy: dict[str, list[str]] = {}
        for signal in self.get_signals():
            parts = signal.split(".")
            if len(parts) > 1:
                scope = ".".join(parts[:-1])
                if scope not in hierarchy:
                    hierarchy[scope] = []
                hierarchy[scope].append(signal)
            else:
                if "root" not in hierarchy:
                    hierarchy["root"] = []
                hierarchy["root"].append(signal)

        return hierarchy

    def get_signal_values(
        self, signal_name: str, start_time: Optional[int] = None, end_time: Optional[int] = None
    ) -> list[tuple[int, Any]]:
        if not self.vcd:
            return []

        try:
            signal_data = self.vcd[signal_name]
            values = [(int(time), value) for time, value in signal_data.tv]

            if start_time is not None or end_time is not None:
                values = [
                    (t, v)
                    for t, v in values
                    if (start_time is None or t >= start_time)
                    and (end_time is None or t <= end_time)
                ]

            return values
        except KeyError:
            logger.warning(f"Signal not found in VCD: {signal_name}")
            return []
        except Exception as e:
            logger.error(f"Error extracting signal values for {signal_name}: {e}")
            return []

    def analyze_signal(
        self, signal_name: str, start_time: Optional[int] = None, end_time: Optional[int] = None
    ) -> SignalAnalysis:
        values = self.get_signal_values(signal_name, start_time, end_time)

        if not values:
            return SignalAnalysis(
                signal_name=signal_name,
                transitions=0,
                issues=["No data found for signal"],
            )

        transitions = len(values) - 1
        initial_value = str(values[0][1]) if values else None
        final_value = str(values[-1][1]) if values else None
        signal_values = [v[1] for v in values]

        issues = []
        if transitions == 0:
            issues.append("Signal never changes (constant value)")

        if initial_value and initial_value in ("x", "X", "z", "Z"):
            issues.append(f"Signal starts with undefined value: {initial_value}")

        if final_value and final_value in ("x", "X", "z", "Z"):
            issues.append(f"Signal ends with undefined value: {final_value}")

        return SignalAnalysis(
            signal_name=signal_name,
            transitions=transitions,
            initial_value=initial_value,
            final_value=final_value,
            values=signal_values,
            issues=issues,
        )

    def get_time_range(self) -> tuple[int, int]:
        if not self.vcd:
            return (0, 0)

        try:
            endtime = self.vcd.endtime
            return (0, int(endtime))
        except Exception:
            return (0, 0)

    def get_timescale(self) -> str:
        if not self.vcd:
            return "1ns"

        try:
            return self.vcd.timescale.get("timescale", "1ns")
        except Exception:
            return "1ns"
