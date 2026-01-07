from ..core.models import RequirementSpec
from ..utils.errors import ValidationError
from ..utils.logger import get_logger

logger = get_logger(__name__)


class RequirementValidator:
    RESERVED_KEYWORDS = {
        "module",
        "endmodule",
        "input",
        "output",
        "inout",
        "wire",
        "reg",
        "parameter",
        "localparam",
        "assign",
        "always",
        "initial",
        "begin",
        "end",
        "if",
        "else",
        "case",
        "casex",
        "casez",
        "default",
        "for",
        "while",
        "repeat",
        "forever",
        "function",
        "task",
        "posedge",
        "negedge",
    }

    @staticmethod
    def validate(spec: RequirementSpec) -> tuple[bool, list[str]]:
        logger.info(f"Validating requirement spec for: {spec.module_name}")
        errors = []

        if not RequirementValidator._validate_module_name(spec.module_name):
            errors.append(
                f"Invalid module name '{spec.module_name}'. "
                "Must start with letter/underscore and contain only alphanumeric/underscore characters."
            )

        if spec.module_name.lower() in RequirementValidator.RESERVED_KEYWORDS:
            errors.append(
                f"Module name '{spec.module_name}' is a Verilog reserved keyword."
            )

        for port in spec.ports:
            if not RequirementValidator._validate_port_name(port.name):
                errors.append(
                    f"Invalid port name '{port.name}'. "
                    "Must start with letter/underscore and contain only alphanumeric/underscore characters."
                )

            if port.name.lower() in RequirementValidator.RESERVED_KEYWORDS:
                errors.append(
                    f"Port name '{port.name}' is a Verilog reserved keyword."
                )

            if port.width < 1:
                errors.append(
                    f"Port '{port.name}' has invalid width {port.width}. Must be >= 1."
                )

        port_names = [p.name for p in spec.ports]
        if len(port_names) != len(set(port_names)):
            duplicates = [
                name for name in port_names if port_names.count(name) > 1
            ]
            errors.append(
                f"Duplicate port names found: {', '.join(set(duplicates))}"
            )

        if not spec.functionality or len(spec.functionality.strip()) < 10:
            errors.append(
                "Functionality description is too short or empty. "
                "Please provide a more detailed description."
            )

        if errors:
            logger.warning(f"Validation failed with {len(errors)} error(s)")
            return False, errors

        logger.info("Validation passed")
        return True, []

    @staticmethod
    def _validate_module_name(name: str) -> bool:
        if not name:
            return False

        if not (name[0].isalpha() or name[0] == "_"):
            return False

        return all(c.isalnum() or c == "_" for c in name)

    @staticmethod
    def _validate_port_name(name: str) -> bool:
        if not name:
            return False

        if not (name[0].isalpha() or name[0] == "_"):
            return False

        return all(c.isalnum() or c == "_" for c in name)

    @staticmethod
    def validate_or_raise(spec: RequirementSpec) -> None:
        valid, errors = RequirementValidator.validate(spec)
        if not valid:
            error_msg = "Requirement validation failed:\n" + "\n".join(
                f"  - {err}" for err in errors
            )
            raise ValidationError(error_msg)
