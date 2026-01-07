import pytest
from pathlib import Path

from prompthdl.verilog.validator import VerilogValidator, ValidationResult


class TestVerilogValidator:
    def test_validate_empty_code(self):
        result = VerilogValidator.validate_verilog_code("")

        assert not result.valid
        assert len(result.errors) > 0
        assert "empty" in result.errors[0].lower()

    def test_validate_no_module(self):
        code = "assign y = a & b;"
        result = VerilogValidator.validate_verilog_code(code)

        assert not result.valid
        assert any("module" in err.lower() for err in result.errors)

    def test_validate_simple_module(self):
        code = """
module simple_and (
    input wire a,
    input wire b,
    output wire y
);
    assign y = a & b;
endmodule
"""
        result = VerilogValidator.validate_verilog_code(code)

        assert result.valid
        assert len(result.errors) == 0

    def test_validate_mismatched_module_endmodule(self):
        code = """
module test1;
endmodule

module test2;
"""
        result = VerilogValidator.validate_verilog_code(code)

        assert not result.valid
        assert any("mismatch" in err.lower() for err in result.errors)

    def test_validate_testbench_missing_dumpfile(self):
        code = """
module test_tb;
    initial begin
        $finish;
    end
endmodule
"""
        result = VerilogValidator.validate_verilog_code(code, is_testbench=True)

        assert any("$dumpfile" in warn.lower() for warn in result.warnings)

    def test_validate_testbench_missing_dumpvars(self):
        code = """
module test_tb;
    initial begin
        $dumpfile("test.vcd");
        $finish;
    end
endmodule
"""
        result = VerilogValidator.validate_verilog_code(code, is_testbench=True)

        assert any("$dumpvars" in warn.lower() for warn in result.warnings)

    def test_validate_testbench_missing_finish(self):
        code = """
module test_tb;
    initial begin
        $dumpfile("test.vcd");
        $dumpvars(0, test_tb);
    end
endmodule
"""
        result = VerilogValidator.validate_verilog_code(code, is_testbench=True)

        assert any("$finish" in warn.lower() or "$stop" in warn.lower() for warn in result.warnings)

    def test_validate_complete_testbench(self):
        code = """
module test_tb;
    initial begin
        $dumpfile("test.vcd");
        $dumpvars(0, test_tb);
        #100;
        $finish;
    end
endmodule
"""
        result = VerilogValidator.validate_verilog_code(code, is_testbench=True)

        assert result.valid

    def test_validate_mismatched_begin_end(self):
        code = """
module test;
    initial begin
        if (a) begin
            $display("test");
        end
endmodule
"""
        result = VerilogValidator.validate_verilog_code(code)

        assert not result.valid
        assert any("begin" in err.lower() and "end" in err.lower() for err in result.errors)

    def test_extract_module_name(self):
        code = "module my_module; endmodule"
        name = VerilogValidator.extract_module_name(code)

        assert name == "my_module"

    def test_extract_module_name_no_module(self):
        code = "assign y = a & b;"
        name = VerilogValidator.extract_module_name(code)

        assert name is None

    def test_has_syntax_errors(self):
        valid_code = "module test; endmodule"
        invalid_code = "assign y = a & b;"

        assert not VerilogValidator.has_syntax_errors(valid_code)
        assert VerilogValidator.has_syntax_errors(invalid_code)

    def test_validate_file(self, tmp_path):
        test_file = tmp_path / "test.v"
        test_file.write_text("module test; endmodule")

        result = VerilogValidator.validate_file(test_file)

        assert result.valid

    def test_validate_missing_file(self, tmp_path):
        test_file = tmp_path / "nonexistent.v"

        result = VerilogValidator.validate_file(test_file)

        assert not result.valid
        assert any("not found" in err.lower() for err in result.errors)


@pytest.fixture
def reference_designs_dir():
    return Path(__file__).parent / "fixtures" / "reference_designs"


class TestValidatorWithReferenceDesigns:
    def test_validate_simple_and_design(self, reference_designs_dir):
        design_file = reference_designs_dir / "simple_and.v"

        if not design_file.exists():
            pytest.skip("Reference design not found")

        result = VerilogValidator.validate_file(design_file)

        assert result.valid

    def test_validate_simple_and_testbench(self, reference_designs_dir):
        testbench_file = reference_designs_dir / "simple_and_tb.v"

        if not testbench_file.exists():
            pytest.skip("Reference testbench not found")

        result = VerilogValidator.validate_file(testbench_file, is_testbench=True)

        assert result.valid

    def test_validate_counter_design(self, reference_designs_dir):
        design_file = reference_designs_dir / "counter.v"

        if not design_file.exists():
            pytest.skip("Reference design not found")

        result = VerilogValidator.validate_file(design_file)

        assert result.valid

    def test_validate_syntax_error_design(self, reference_designs_dir):
        design_file = reference_designs_dir / "syntax_error.v"

        if not design_file.exists():
            pytest.skip("Reference design not found")

        result = VerilogValidator.validate_file(design_file)

        assert not result.valid
