`timescale 1ns/1ps

module counter_tb;
    reg clk, rst;
    wire [7:0] count;

    counter uut (
        .clk(clk),
        .rst(rst),
        .count(count)
    );

    initial begin
        clk = 0;
        forever #5 clk = ~clk;
    end

    initial begin
        $dumpfile("counter_tb.vcd");
        $dumpvars(0, counter_tb);

        rst = 1;
        #20 rst = 0;

        #500;

        if (count > 8'd0) begin
            $display("ASSERTION PASSED: Counter incremented");
        end else begin
            $display("ASSERTION FAILED: Counter did not increment");
        end

        $finish;
    end

endmodule
