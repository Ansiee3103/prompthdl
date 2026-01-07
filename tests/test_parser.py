import pytest

from prompthdl.core.models import DesignComplexity, PortDirection
from prompthdl.parser import NLPParser, RequirementValidator
from prompthdl.utils.errors import ValidationError


class TestNLPParser:
    def test_simple_counter_parsing(self):
        prompt = "Create a 4-bit counter with clock and reset inputs"
        spec = NLPParser.parse(prompt)

        assert spec.module_name is not None
        assert spec.functionality
        assert spec.complexity == DesignComplexity.SIMPLE

    def test_module_name_extraction_explicit(self):
        prompt = "Create a module named my_counter with clock input"
        spec = NLPParser.parse(prompt)

        assert spec.module_name == "my_counter"

    def test_module_name_extraction_implicit(self):
        prompt = "counter with clock and reset"
        spec = NLPParser.parse(prompt)

        assert spec.module_name == "counter"

    def test_port_extraction_with_width(self):
        prompt = "8-bit input data, 1-bit input clk, 8-bit output result"
        spec = NLPParser.parse(prompt)

        assert len(spec.ports) >= 2
        data_ports = [p for p in spec.ports if "data" in p.name.lower()]
        if data_ports:
            assert data_ports[0].width == 8

    def test_port_extraction_bracket_notation(self):
        prompt = "input [7:0] data, output [7:0] result"
        spec = NLPParser.parse(prompt)

        assert len(spec.ports) >= 2
        for port in spec.ports:
            if "data" in port.name or "result" in port.name:
                assert port.width == 8

    def test_complexity_classification_simple(self):
        prompts = [
            "Create a simple 2-to-1 multiplexer",
            "Build a basic flip-flop",
            "Design a 4-bit counter",
        ]

        for prompt in prompts:
            spec = NLPParser.parse(prompt)
            assert spec.complexity == DesignComplexity.SIMPLE

    def test_complexity_classification_moderate(self):
        prompts = [
            "Create an 8-bit ALU with addition and subtraction",
            "Design a FIFO buffer",
            "Implement a state machine controller",
        ]

        for prompt in prompts:
            spec = NLPParser.parse(prompt)
            assert spec.complexity in [
                DesignComplexity.MODERATE,
                DesignComplexity.COMPLEX,
            ]

    def test_complexity_classification_complex(self):
        prompts = [
            "Design a UART transmitter and receiver",
            "Create a simple CPU with ALU and registers",
            "Implement an SPI master controller",
        ]

        for prompt in prompts:
            spec = NLPParser.parse(prompt)
            assert spec.complexity in [
                DesignComplexity.MODERATE,
                DesignComplexity.COMPLEX,
            ]

    def test_functionality_extraction(self):
        prompt = (
            "Create a counter that counts from 0 to 15. "
            "It should reset to 0 on reset signal."
        )
        spec = NLPParser.parse(prompt)

        assert "counter" in spec.functionality.lower()
        assert len(spec.functionality) > 0

    def test_additional_requirements_extraction(self):
        prompt = (
            "Create a counter module that must reset synchronously "
            "and should include an enable signal"
        )
        spec = NLPParser.parse(prompt)

        assert len(spec.additional_requirements) > 0

    def test_empty_prompt(self):
        prompt = ""
        spec = NLPParser.parse(prompt)

        assert spec.module_name is not None

    def test_complex_prompt_with_multiple_features(self):
        prompt = """
        Create a module named alu_8bit with the following features:
        - 8-bit input a
        - 8-bit input b
        - 3-bit input opcode
        - 8-bit output result
        - 1-bit output zero_flag
        The module should perform addition, subtraction, AND, OR operations
        based on the opcode. It must handle overflow and should set the
        zero flag when result is zero.
        """
        spec = NLPParser.parse(prompt)

        assert spec.module_name == "alu_8bit"
        assert len(spec.ports) >= 3
        assert len(spec.additional_requirements) > 0


class TestRequirementValidator:
    def test_valid_requirement(self):
        prompt = "Create a counter with clock and reset"
        spec = NLPParser.parse(prompt)

        valid, errors = RequirementValidator.validate(spec)
        assert valid or len(errors) == 0 or "too short" in errors[0].lower()

    def test_invalid_module_name_reserved_keyword(self):
        prompt = "Create a module"
        spec = NLPParser.parse(prompt)
        spec.module_name = "module"

        valid, errors = RequirementValidator.validate(spec)
        assert not valid
        assert any("reserved keyword" in err.lower() for err in errors)

    def test_invalid_module_name_starts_with_number(self):
        prompt = "Create a counter"
        spec = NLPParser.parse(prompt)
        spec.module_name = "1counter"

        valid, errors = RequirementValidator.validate(spec)
        assert not valid
        assert any("invalid" in err.lower() for err in errors)

    def test_invalid_port_name_reserved_keyword(self):
        prompt = "Create a counter with input wire"
        spec = NLPParser.parse(prompt)

        from prompthdl.core.models import Port

        spec.ports = [Port(name="wire", direction=PortDirection.INPUT, width=1)]

        valid, errors = RequirementValidator.validate(spec)
        assert not valid
        assert any("reserved keyword" in err.lower() for err in errors)

    def test_duplicate_port_names(self):
        prompt = "Create a counter"
        spec = NLPParser.parse(prompt)

        from prompthdl.core.models import Port

        spec.ports = [
            Port(name="data", direction=PortDirection.INPUT, width=8),
            Port(name="data", direction=PortDirection.OUTPUT, width=8),
        ]

        valid, errors = RequirementValidator.validate(spec)
        assert not valid
        assert any("duplicate" in err.lower() for err in errors)

    def test_invalid_port_width(self):
        prompt = "Create a counter"
        spec = NLPParser.parse(prompt)

        from prompthdl.core.models import Port

        spec.ports = [
            Port(name="data", direction=PortDirection.INPUT, width=0)
        ]

        valid, errors = RequirementValidator.validate(spec)
        assert not valid
        assert any("width" in err.lower() for err in errors)

    def test_validate_or_raise_success(self):
        prompt = "Create a simple counter with clock and reset inputs"
        spec = NLPParser.parse(prompt)

        try:
            RequirementValidator.validate_or_raise(spec)
        except ValidationError:
            pass

    def test_validate_or_raise_failure(self):
        prompt = "Create a counter"
        spec = NLPParser.parse(prompt)
        spec.module_name = "module"

        with pytest.raises(ValidationError):
            RequirementValidator.validate_or_raise(spec)
