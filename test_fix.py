import re

def extract_verilog_modules(content: str) -> list[str]:
    # Find all module...endmodule blocks
    modules = re.findall(
        r"(module\s+[a-zA-Z_][a-zA-Z0-9_]*.*?\s+endmodule)",
        content,
        re.DOTALL | re.IGNORECASE
    )
    return [m.strip() for m in modules]

def improved_extract_code_blocks(response_text: str) -> tuple[str, str]:
    # First, find markdown code blocks
    markdown_blocks = re.findall(
        r"```(?:verilog)?\s*(.*?)```",
        response_text,
        re.DOTALL | re.IGNORECASE,
    )
    
    all_modules = []
    for block in markdown_blocks:
        modules_in_block = extract_verilog_modules(block)
        if modules_in_block:
            all_modules.extend(modules_in_block)
        else:
            # If no module found via regex, maybe it's just raw code
            if block.strip():
                all_modules.append(block.strip())
                
    if len(all_modules) < 2:
        # Fallback: if no markdown blocks found, try searching the whole text for modules
        if not all_modules:
            all_modules = extract_verilog_modules(response_text)
            
        if len(all_modules) < 2:
             print(f"FAILED: Found {len(all_modules)} modules")
             return None
             
    design_code = all_modules[0]
    testbench_code = all_modules[1]
    
    # Heuristic: try to identify which one is the testbench
    # Usually testbench contains $dumpfile, $dumpvars, or ends with _tb or _testbench
    if "testbench" in all_modules[0].lower() or "$dumpvars" in all_modules[0]:
        if "testbench" not in all_modules[1].lower() and "$dumpvars" not in all_modules[1]:
             # Swap them
             design_code, testbench_code = all_modules[1], all_modules[0]
             
    print(f"SUCCESS: Extracted {len(all_modules)} modules")
    print(f"Design starts with: {design_code[:50]}...")
    print(f"Testbench starts with: {testbench_code[:50]}...")
    return design_code, testbench_code

# Test with the merged output
merged_output = """
```verilog
module adder_2bit(
    input wire A1, A0, B1, B0,
    output reg [1:0] SUM, CARRY
);
...
endmodule

module adder_2bit_testbench();
...
endmodule
```
"""

improved_extract_code_blocks(merged_output)
