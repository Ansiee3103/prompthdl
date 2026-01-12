from typing import Optional


class TestbenchTemplate:
    @staticmethod
    def generate_testbench_skeleton(
        module_name: str,
        vcd_filename: Optional[str] = None,
        timescale: str = "1ns/1ps",
    ) -> str:
        if vcd_filename is None:
            vcd_filename = "waveform.vcd"

        template = f"""`timescale {timescale}

module {module_name}_tb;

    // Signal declarations
    reg clk;
    reg rst;
    // TODO: Add other signals matching DUT ports exactly
    
    // Units Under Test (UUT)
    {module_name} uut (
        .clk(clk),
        .rst(rst)
        // TODO: Connect other ports
    );

    // Clock generation (Standalone)
    initial begin
        clk = 0;
        forever #5 clk = ~clk; // 100MHz clock
    end

    // VCD dump for waveform viewing
    initial begin
        $dumpfile("{vcd_filename}");
        $dumpvars(0, {module_name}_tb);
    end

    // Test stimulus and self-checking
    initial begin
        // Reset sequence
        rst = 1;
        #20 rst = 0;
        
        // TODO: Add exhaustive test vectors and assertions
        // if (dut_output !== expected) $display("ASSERTION FAILED");

        #1000;
        $finish;
    end

endmodule
"""
        return template

    @staticmethod
    def generate_clock_block(clock_name: str = "clk", period_ns: int = 10) -> str:
        half_period = period_ns // 2
        return f"""    // Clock generation
    initial begin
        {clock_name} = 0;
        forever #{half_period} {clock_name} = ~{clock_name};
    end
"""

    @staticmethod
    def generate_reset_block(
        reset_name: str = "rst",
        active_high: bool = True,
        duration_ns: int = 20,
    ) -> str:
        if active_high:
            return f"""    // Reset generation
    initial begin
        {reset_name} = 1;
        #{duration_ns} {reset_name} = 0;
    end
"""
        else:
            return f"""    // Reset generation
    initial begin
        {reset_name} = 0;
        #{duration_ns} {reset_name} = 1;
    end
"""

    @staticmethod
    def generate_assertion(
        signal_name: str,
        expected_value: str,
        time_delay: int = 0,
        message: Optional[str] = None,
    ) -> str:
        if message is None:
            message = f"{signal_name} should be {expected_value}"

        return f"""        #{time_delay};
        if ({signal_name} !== {expected_value}) begin
            $display("ASSERTION FAILED: {message}");
            $display("  Expected: %b, Got: %b", {expected_value}, {signal_name});
        end else begin
            $display("ASSERTION PASSED: {message}");
        end
"""

    @staticmethod
    def generate_monitor_block(signals: list[str]) -> str:
        signal_format = " ".join([f"{sig}=%b" for sig in signals])
        signal_list = ", ".join(signals)

        return f"""    // Monitor signals
    initial begin
        $monitor("Time=%0t {signal_format}", $time, {signal_list});
    end
"""

    @staticmethod
    def generate_vcd_dump(
        vcd_filename: str,
        tb_module_name: str,
        dump_level: int = 0,
    ) -> str:
        return f"""    // VCD dump configuration
    initial begin
        $dumpfile("{vcd_filename}");
        $dumpvars({dump_level}, {tb_module_name});
    end
"""

    @staticmethod
    def generate_finish_block(simulation_time_ns: int = 1000) -> str:
        return f"""    // Finish simulation
    initial begin
        #{simulation_time_ns};
        $display("Simulation finished at time %0t", $time);
        $finish;
    end
"""

    @staticmethod
    def generate_full_testbench(
        module_name: str,
        ports: dict[str, dict],
        has_clock: bool = False,
        has_reset: bool = False,
        simulation_time: int = 1000,
    ) -> str:
        vcd_filename = "waveform.vcd"
        tb_name = f"{module_name}_tb"

        signal_declarations = []
        port_connections = []

        for port_name, port_info in ports.items():
            direction = port_info.get("direction", "input")
            width = port_info.get("width", 1)

            if direction == "input":
                if width > 1:
                    signal_declarations.append(f"    reg [{width-1}:0] {port_name};")
                else:
                    signal_declarations.append(f"    reg {port_name};")
            else:
                if width > 1:
                    signal_declarations.append(f"    wire [{width-1}:0] {port_name};")
                else:
                    signal_declarations.append(f"    wire {port_name};")

            port_connections.append(f"        .{port_name}({port_name})")

        signals_str = "\n".join(signal_declarations)
        connections_str = ",\n".join(port_connections)

        testbench = f"""`timescale 1ns/1ps

module {tb_name};

    // Signal declarations (widths matching DUT exactly)
{signals_str}
    
    // Units Under Test (UUT)
    {module_name} uut (
{connections_str}
    );

    // VCD dump for waveform viewing
    initial begin
        $dumpfile("{vcd_filename}");
        $dumpvars(0, {tb_name});
    end
"""

        if has_clock:
            testbench += "\n" + TestbenchTemplate.generate_clock_block()

        testbench += """
    initial begin
        // Initialize inputs and reset
"""
        if has_reset:
            testbench += "        rst = 1;\n"

        for port_name, port_info in ports.items():
            if port_info.get("direction") == "input" and port_name != "rst":
                testbench += f"        {port_name} = 0;\n"

        if has_reset:
            testbench += "        #20 rst = 0;\n"

        testbench += f"""
        // Test stimulus
        #100;
        
        // TODO: Add self-checking assertions here
        // if (out !== expected) $display("ASSERTION FAILED");

        #{simulation_time};
        $display("Simulation finished successfully at time %0t", $time);
        $finish;
    end

endmodule
"""

        return testbench
