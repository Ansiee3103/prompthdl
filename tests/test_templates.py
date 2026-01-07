import pytest
from prompthdl.verilog.templates import TestbenchTemplate


class TestTestbenchTemplate:
    def test_generate_testbench_skeleton(self):
        tb_code = TestbenchTemplate.generate_testbench_skeleton("test_module")

        assert "module test_module_tb" in tb_code
        assert "$dumpfile" in tb_code
        assert "$dumpvars" in tb_code
        assert "$finish" in tb_code
        assert "test_module uut" in tb_code

    def test_generate_testbench_skeleton_custom_vcd(self):
        tb_code = TestbenchTemplate.generate_testbench_skeleton(
            "test_module", vcd_filename="custom.vcd"
        )

        assert "$dumpfile(\"custom.vcd\")" in tb_code

    def test_generate_testbench_skeleton_custom_timescale(self):
        tb_code = TestbenchTemplate.generate_testbench_skeleton(
            "test_module", timescale="1us/1ns"
        )

        assert "`timescale 1us/1ns" in tb_code

    def test_generate_clock_block(self):
        clock_code = TestbenchTemplate.generate_clock_block("clk", 10)

        assert "clk = 0" in clock_code
        assert "#5" in clock_code
        assert "forever" in clock_code

    def test_generate_clock_block_custom_name(self):
        clock_code = TestbenchTemplate.generate_clock_block("my_clk", 20)

        assert "my_clk" in clock_code
        assert "#10" in clock_code

    def test_generate_reset_block_active_high(self):
        reset_code = TestbenchTemplate.generate_reset_block("rst", active_high=True)

        assert "rst = 1" in reset_code
        assert "rst = 0" in reset_code

    def test_generate_reset_block_active_low(self):
        reset_code = TestbenchTemplate.generate_reset_block("rst_n", active_high=False)

        assert "rst_n = 0" in reset_code
        assert "rst_n = 1" in reset_code

    def test_generate_reset_block_custom_duration(self):
        reset_code = TestbenchTemplate.generate_reset_block("rst", duration_ns=50)

        assert "#50" in reset_code

    def test_generate_assertion(self):
        assertion_code = TestbenchTemplate.generate_assertion("data_out", "8'hFF")

        assert "data_out" in assertion_code
        assert "8'hFF" in assertion_code
        assert "ASSERTION" in assertion_code

    def test_generate_assertion_custom_message(self):
        assertion_code = TestbenchTemplate.generate_assertion(
            "data_out", "8'hFF", message="Output should be 0xFF"
        )

        assert "Output should be 0xFF" in assertion_code

    def test_generate_assertion_with_delay(self):
        assertion_code = TestbenchTemplate.generate_assertion(
            "data_out", "8'hFF", time_delay=100
        )

        assert "#100" in assertion_code

    def test_generate_monitor_block(self):
        monitor_code = TestbenchTemplate.generate_monitor_block(["clk", "rst", "data"])

        assert "$monitor" in monitor_code
        assert "clk" in monitor_code
        assert "rst" in monitor_code
        assert "data" in monitor_code

    def test_generate_vcd_dump(self):
        vcd_code = TestbenchTemplate.generate_vcd_dump("test.vcd", "test_tb")

        assert "$dumpfile(\"test.vcd\")" in vcd_code
        assert "$dumpvars(0, test_tb)" in vcd_code

    def test_generate_vcd_dump_custom_level(self):
        vcd_code = TestbenchTemplate.generate_vcd_dump("test.vcd", "test_tb", dump_level=1)

        assert "$dumpvars(1, test_tb)" in vcd_code

    def test_generate_finish_block(self):
        finish_code = TestbenchTemplate.generate_finish_block(1000)

        assert "#1000" in finish_code
        assert "$finish" in finish_code

    def test_generate_full_testbench_simple(self):
        ports = {
            "a": {"direction": "input", "width": 1},
            "b": {"direction": "input", "width": 1},
            "y": {"direction": "output", "width": 1},
        }

        tb_code = TestbenchTemplate.generate_full_testbench("simple_and", ports)

        assert "module simple_and_tb" in tb_code
        assert "simple_and uut" in tb_code
        assert "reg a" in tb_code
        assert "reg b" in tb_code
        assert "wire y" in tb_code
        assert ".a(a)" in tb_code
        assert ".b(b)" in tb_code
        assert ".y(y)" in tb_code

    def test_generate_full_testbench_with_clock(self):
        ports = {
            "clk": {"direction": "input", "width": 1},
            "data": {"direction": "output", "width": 8},
        }

        tb_code = TestbenchTemplate.generate_full_testbench(
            "test_module", ports, has_clock=True
        )

        assert "clk = 0" in tb_code
        assert "forever" in tb_code

    def test_generate_full_testbench_with_reset(self):
        ports = {
            "rst": {"direction": "input", "width": 1},
            "data": {"direction": "output", "width": 8},
        }

        tb_code = TestbenchTemplate.generate_full_testbench(
            "test_module", ports, has_reset=True
        )

        assert "rst = 1" in tb_code or "rst = 0" in tb_code

    def test_generate_full_testbench_multi_bit(self):
        ports = {
            "data_in": {"direction": "input", "width": 8},
            "data_out": {"direction": "output", "width": 16},
        }

        tb_code = TestbenchTemplate.generate_full_testbench("test_module", ports)

        assert "reg [7:0] data_in" in tb_code
        assert "wire [15:0] data_out" in tb_code
