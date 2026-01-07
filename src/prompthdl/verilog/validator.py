import re
from pathlib import Path
from typing import Optional

from ..core.models import ErrorType


class ValidationResult:
    def __init__(self, valid: bool, errors: list[str], warnings: list[str]):
        self.valid = valid
        self.errors = errors
        self.warnings = warnings


class VerilogValidator:
    @staticmethod
    def validate_verilog_code(code: str, is_testbench: bool = False) -> ValidationResult:
        errors = []
        warnings = []

        if not code.strip():
            errors.append("Code is empty")
            return ValidationResult(False, errors, warnings)

        if not re.search(r"\bmodule\s+\w+", code):
            errors.append("No module declaration found")

        module_matches = re.findall(r"\bmodule\s+(\w+)", code)
        endmodule_count = len(re.findall(r"\bendmodule\b", code))

        if len(module_matches) != endmodule_count:
            errors.append(
                f"Mismatch: {len(module_matches)} module(s) but {endmodule_count} endmodule(s)"
            )

        if is_testbench:
            if not re.search(r"\$dumpfile\s*\(", code):
                warnings.append("Testbench missing $dumpfile() - VCD won't be generated")

            if not re.search(r"\$dumpvars", code):
                warnings.append("Testbench missing $dumpvars - VCD won't be generated")

            if not re.search(r"\$finish", code) and not re.search(r"\$stop", code):
                warnings.append("Testbench missing $finish or $stop - simulation may not terminate")

            if not re.search(r"\binitial\b", code):
                warnings.append("Testbench has no initial block")

        open_begin = len(re.findall(r"\bbegin\b", code))
        close_end = len(re.findall(r"\bend\b", code))
        if open_begin != close_end:
            errors.append(
                f"Mismatch: {open_begin} 'begin' but {close_end} 'end'"
            )

        if re.search(r"[^\w]if\s*\(.*\)\s*(?!begin)\w", code):
            warnings.append("Potential missing 'begin' after if statement")

        if re.search(r"//.*module|//.*endmodule", code):
            warnings.append("Module declarations/endings appear to be commented out")

        return ValidationResult(len(errors) == 0, errors, warnings)

    @staticmethod
    def validate_file(file_path: Path, is_testbench: bool = False) -> ValidationResult:
        if not file_path.exists():
            return ValidationResult(False, [f"File not found: {file_path}"], [])

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                code = f.read()
            return VerilogValidator.validate_verilog_code(code, is_testbench)
        except Exception as e:
            return ValidationResult(False, [f"Error reading file: {str(e)}"], [])

    @staticmethod
    def extract_module_name(code: str) -> Optional[str]:
        match = re.search(r"\bmodule\s+(\w+)", code)
        return match.group(1) if match else None

    @staticmethod
    def has_syntax_errors(code: str) -> bool:
        result = VerilogValidator.validate_verilog_code(code)
        return not result.valid
