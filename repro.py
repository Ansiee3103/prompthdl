import ollama
import re

SYSTEM_PROMPT = """You are an expert Verilog hardware design engineer. Your task is to generate clean, synthesizable Verilog code based on user requirements.

Guidelines:
1. Generate complete, working Verilog modules with proper syntax
2. Follow IEEE 1364-2001 Verilog standard
3. Include both the design module and a comprehensive testbench
4. Use clear, descriptive signal names
5. Add proper timescale directives
6. Include $dumpfile and $dumpvars for VCD waveform generation in testbenches
7. Use non-blocking assignments (<=) in sequential logic
8. Use blocking assignments (=) in combinational logic
9. Avoid latches unless explicitly required
10. Include proper initial blocks and reset logic

Output format:
Provide TWO code blocks in your response:
1. First code block: The design module (marked with ```verilog)
2. Second code block: The testbench (marked with ```verilog)

Separate the blocks with a clear label like "// TESTBENCH" or "Design:" and "Testbench:".
"""

def build_generation_prompt(prompt_text):
    return f"""Generate Verilog code for the following hardware design:

Module Name: adder_2bit
Functionality: {prompt_text}

Design Complexity: MODERATE

Provide:
1. Complete Verilog design module
2. Comprehensive testbench with:
   - Test vectors covering all functionality
   - Proper timescale and clock generation (if needed)
   - VCD dump generation ($dumpfile, $dumpvars)
   - Display statements showing test results
   - Assertions or checks to verify correct behavior
"""

def test_extraction(response_text):
    code_blocks = re.findall(
        r"```(?:verilog)?\s*(.*?)```",
        response_text,
        re.DOTALL | re.IGNORECASE,
    )
    print(f"DEBUG: Found {len(code_blocks)} code blocks")
    for i, block in enumerate(code_blocks):
        print(f"BLOCK {i}:\n{block[:100]}...\n")
    return code_blocks

def main():
    model = "llama3.2:3b"
    prompt = build_generation_prompt("create a 2-bit adder code in verilog")
    
    print(f"Calling Ollama with model {model}...")
    try:
        response = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
        content = response["message"]["content"]
        print("RAW RESPONSE:\n" + "="*40)
        print(content)
        print("="*40)
        
        test_extraction(content)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
