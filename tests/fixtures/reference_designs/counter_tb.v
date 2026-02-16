`timescale 1ns/1ps

module counter_tb;

reg clk;
reg rst;
wire [3:0] count;

counter dut (
    .clk(clk),
    .rst(rst),
    .count(count)
);

initial begin
    $dumpfile("counter.vcd");
    $dumpvars(0, counter_tb);
    
    clk = 0;
    rst = 1;
    #10 rst = 0;
    
    #200;
    
    if (count == 4'd10) begin
        $display("PASS: Counter reached expected value");
    end else begin
        $display("FAIL: Counter value is %d, expected 10", count);
    end
    
    $finish;
end

always #5 clk = ~clk;

endmodule
