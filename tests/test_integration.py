import tempfile
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from prompthdl.core.models import (
    CodeArtifact,
    DesignComplexity,
    ErrorType,
    LLMMode,
    Port,
    PortDirection,
    RequirementSpec,
    VerificationResult,
)
from prompthdl.core.orchestrator import Orchestrator
from prompthdl.llm.offline import OfflineLLM
from prompthdl.llm.online import OnlineLLM
from prompthdl.llm.strategy import LLMManager, RetryStrategy
from prompthdl.parser.nlp_parser import NLPParser
from prompthdl.simulation.verifier import Verifier
from prompthdl.verilog.compiler import VerilogCompiler
from prompthdl.verilog.simulator import VerilogSimulator


class TestEndToEndPipeline:
    """Test the complete pipeline from prompt to verified code"""

    @pytest.fixture
    def mock_offline_llm(self):
        """Mock offline LLM that returns valid code"""
        llm = Mock(spec=OfflineLLM)
        
        design_code = """module counter_4bit(
    input wire clk,
    input wire rst,
    output reg [3:0] count
);

always @(posedge clk) begin
    if (rst)
        count <= 4'b0000;
    else
        count <= count + 1;
end

endmodule
"""
        
        testbench_code = """module counter_4bit_tb;

reg clk;
reg rst;
wire [3:0] count;

counter_4bit uut (
    .clk(clk),
    .rst(rst),
    .count(count)
);

initial begin
    $dumpfile("counter_4bit.vcd");
    $dumpvars(0, counter_4bit_tb);
    
    clk = 0;
    rst = 1;
    #10 rst = 0;
    #100 $finish;
end

always #5 clk = ~clk;

endmodule
"""
        
        llm.generate_code.return_value = CodeArtifact(
            design_code=design_code,
            testbench_code=testbench_code,
            llm_mode=LLMMode.OFFLINE,
            generation_time=2.0,
        )
        
        return llm

    @pytest.fixture
    def mock_online_llm(self):
        """Mock online LLM that returns valid code"""
        llm = Mock(spec=OnlineLLM)
        
        design_code = """module counter_4bit(
    input wire clk,
    input wire rst,
    output reg [3:0] count
);

always @(posedge clk) begin
    if (rst)
        count <= 4'b0000;
    else
        count <= count + 1;
end

endmodule
"""
        
        testbench_code = """module counter_4bit_tb;

reg clk;
reg rst;
wire [3:0] count;

counter_4bit uut (
    .clk(clk),
    .rst(rst),
    .count(count)
);

initial begin
    $dumpfile("counter_4bit.vcd");
    $dumpvars(0, counter_4bit_tb);
    
    clk = 0;
    rst = 1;
    #10 rst = 0;
    #100 $finish;
end

always #5 clk = ~clk;

endmodule
"""
        
        llm.generate_code.return_value = CodeArtifact(
            design_code=design_code,
            testbench_code=testbench_code,
            llm_mode=LLMMode.ONLINE,
            generation_time=1.5,
        )
        
        llm.refine_code.return_value = CodeArtifact(
            design_code=design_code,
            testbench_code=testbench_code,
            llm_mode=LLMMode.ONLINE,
            generation_time=1.8,
        )
        
        return llm

    def test_simple_pipeline_success(
        self, temp_dir, sample_requirement_spec, mock_offline_llm
    ):
        """Test successful end-to-end pipeline with simple design"""
        strategy = RetryStrategy(max_iterations=3, allow_online=False)
        llm_manager = LLMManager(
            offline_llm=mock_offline_llm,
            strategy=strategy,
        )
        
        with patch.object(VerilogCompiler, 'compile') as mock_compile, \
             patch.object(VerilogSimulator, 'simulate') as mock_simulate, \
             patch.object(Verifier, 'verify') as mock_verify:
            
            mock_compile.return_value = MagicMock(success=True, output_file=temp_dir / "test.vvp")
            mock_simulate.return_value = MagicMock(success=True, vcd_file=temp_dir / "test.vcd")
            mock_verify.return_value = VerificationResult(
                passed=True,
                assertions_passed=5,
                assertions_failed=0,
            )
            
            orchestrator = Orchestrator(
                llm_manager=llm_manager,
                output_dir=temp_dir,
            )
            
            result = orchestrator.run(sample_requirement_spec)
            
            assert result.final_success is True
            assert len(result.iterations) == 1
            assert result.final_code is not None
            assert result.final_verification.passed is True
            assert mock_offline_llm.generate_code.call_count == 1

    def test_pipeline_with_refinement(
        self, temp_dir, sample_requirement_spec, mock_offline_llm
    ):
        """Test pipeline with error correction and refinement"""
        strategy = RetryStrategy(max_iterations=3, allow_online=False)
        llm_manager = LLMManager(
            offline_llm=mock_offline_llm,
            strategy=strategy,
        )
        
        call_count = 0
        
        def mock_verify_side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return VerificationResult(
                    passed=False,
                    error_type=ErrorType.COMPILATION,
                    error_messages=["Syntax error on line 10"],
                    suggestions=["Check semicolon placement"],
                )
            else:
                return VerificationResult(
                    passed=True,
                    assertions_passed=5,
                    assertions_failed=0,
                )
        
        with patch.object(VerilogCompiler, 'compile') as mock_compile, \
             patch.object(VerilogSimulator, 'simulate') as mock_simulate, \
             patch.object(Verifier, 'verify') as mock_verify:
            
            mock_compile.return_value = MagicMock(success=True, output_file=temp_dir / "test.vvp")
            mock_simulate.return_value = MagicMock(success=True, vcd_file=temp_dir / "test.vcd")
            mock_verify.side_effect = mock_verify_side_effect
            
            orchestrator = Orchestrator(
                llm_manager=llm_manager,
                output_dir=temp_dir,
            )
            
            result = orchestrator.run(sample_requirement_spec)
            
            assert result.final_success is True
            assert len(result.iterations) == 2
            assert mock_offline_llm.refine_code.call_count == 1

    def test_pipeline_max_iterations(
        self, temp_dir, sample_requirement_spec, mock_offline_llm
    ):
        """Test pipeline reaching max iterations"""
        strategy = RetryStrategy(max_iterations=2, allow_online=False)
        llm_manager = LLMManager(
            offline_llm=mock_offline_llm,
            strategy=strategy,
        )
        
        with patch.object(VerilogCompiler, 'compile') as mock_compile, \
             patch.object(VerilogSimulator, 'simulate') as mock_simulate, \
             patch.object(Verifier, 'verify') as mock_verify:
            
            mock_compile.return_value = MagicMock(success=False)
            mock_verify.return_value = VerificationResult(
                passed=False,
                error_type=ErrorType.COMPILATION,
                error_messages=["Persistent error"],
            )
            
            orchestrator = Orchestrator(
                llm_manager=llm_manager,
                output_dir=temp_dir,
            )
            
            result = orchestrator.run(sample_requirement_spec)
            
            assert result.final_success is False
            assert len(result.iterations) == 2
            assert result.error_summary is not None

    def test_pipeline_offline_to_online_escalation(
        self, temp_dir, sample_requirement_spec, mock_offline_llm, mock_online_llm
    ):
        """Test escalation from offline to online LLM"""
        strategy = RetryStrategy(
            max_iterations=5,
            max_offline_attempts=2,
            allow_online=True,
        )
        llm_manager = LLMManager(
            offline_llm=mock_offline_llm,
            online_llm=mock_online_llm,
            strategy=strategy,
        )
        
        call_count = 0
        
        def mock_verify_side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                return VerificationResult(
                    passed=False,
                    error_type=ErrorType.LOGIC,
                    error_messages=["Logic error"],
                )
            else:
                return VerificationResult(
                    passed=True,
                    assertions_passed=5,
                )
        
        with patch.object(VerilogCompiler, 'compile') as mock_compile, \
             patch.object(VerilogSimulator, 'simulate') as mock_simulate, \
             patch.object(Verifier, 'verify') as mock_verify:
            
            mock_compile.return_value = MagicMock(success=True, output_file=temp_dir / "test.vvp")
            mock_simulate.return_value = MagicMock(success=True, vcd_file=temp_dir / "test.vcd")
            mock_verify.side_effect = mock_verify_side_effect
            
            orchestrator = Orchestrator(
                llm_manager=llm_manager,
                output_dir=temp_dir,
            )
            
            result = orchestrator.run(sample_requirement_spec)
            
            assert result.final_success is True
            assert len(result.iterations) >= 3
            
            online_iterations = [
                it for it in result.iterations if it.llm_mode == LLMMode.ONLINE
            ]
            assert len(online_iterations) > 0


class TestComplexPrompts:
    """Test with various complex prompts"""

    @pytest.fixture
    def complex_prompts(self):
        """Collection of complex sample prompts"""
        return [
            "Create a 4-bit counter with synchronous reset",
            "Design an 8-bit ALU with addition and subtraction",
            "Implement a simple shift register with parallel load",
            "Create a basic FSM for a traffic light controller",
            "Design a 16-bit adder using ripple-carry architecture",
        ]

    def test_parser_handles_complex_prompts(self, complex_prompts):
        """Test that parser can handle various complex prompts"""
        parser = NLPParser()
        
        for prompt in complex_prompts:
            spec = parser.parse(prompt)
            
            assert spec.module_name is not None
            assert len(spec.module_name) > 0
            assert spec.functionality is not None
            assert spec.complexity in [
                DesignComplexity.SIMPLE,
                DesignComplexity.MODERATE,
                DesignComplexity.COMPLEX,
            ]

    def test_alu_design_prompt(self):
        """Test ALU design prompt parsing"""
        parser = NLPParser()
        prompt = "Design an 8-bit ALU with addition, subtraction, AND, and OR operations"
        
        spec = parser.parse(prompt)
        
        assert "alu" in spec.module_name.lower()
        assert spec.complexity in [DesignComplexity.MODERATE, DesignComplexity.COMPLEX]

    def test_uart_design_prompt(self):
        """Test UART design prompt parsing"""
        parser = NLPParser()
        prompt = "Implement a UART transmitter with configurable baud rate"
        
        spec = parser.parse(prompt)
        
        assert "uart" in spec.module_name.lower()
        assert spec.complexity in [DesignComplexity.MODERATE, DesignComplexity.COMPLEX]


class TestRetryStrategy:
    """Test retry strategy and escalation logic"""

    def test_retry_strategy_initialization(self):
        """Test retry strategy initialization"""
        strategy = RetryStrategy(
            max_iterations=5,
            max_offline_attempts=3,
            allow_online=True,
        )
        
        assert strategy.max_iterations == 5
        assert strategy.max_offline_attempts == 3
        assert strategy.allow_online is True
        assert strategy.current_iteration == 0

    def test_retry_strategy_should_continue(self):
        """Test should_continue logic"""
        strategy = RetryStrategy(max_iterations=3)
        
        assert strategy.should_continue() is True
        
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error")
        assert strategy.should_continue() is True
        
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error")
        assert strategy.should_continue() is True
        
        strategy.record_attempt(LLMMode.OFFLINE, True)
        assert strategy.should_continue() is False

    def test_retry_strategy_escalation(self):
        """Test offline to online escalation"""
        strategy = RetryStrategy(
            max_iterations=5,
            max_offline_attempts=2,
            allow_online=True,
        )
        
        assert strategy.should_escalate_to_online() is False
        
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error 1")
        assert strategy.should_escalate_to_online() is False
        
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error 2")
        assert strategy.should_escalate_to_online() is True

    def test_retry_strategy_no_online_escalation(self):
        """Test that escalation doesn't happen when allow_online=False"""
        strategy = RetryStrategy(
            max_iterations=5,
            max_offline_attempts=2,
            allow_online=False,
        )
        
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error 1")
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error 2")
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error 3")
        
        assert strategy.should_escalate_to_online() is False

    def test_retry_strategy_summary(self):
        """Test retry strategy summary generation"""
        strategy = RetryStrategy(max_iterations=5, allow_online=True)
        
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error 1")
        strategy.record_attempt(LLMMode.OFFLINE, False, "Error 2")
        strategy.record_attempt(LLMMode.ONLINE, True)
        
        summary = strategy.get_summary()
        
        assert summary["total_iterations"] == 3
        assert summary["offline_attempts"] == 2
        assert summary["online_attempts"] == 1
        assert summary["successful_attempts"] == 1
        assert summary["final_mode"] == LLMMode.ONLINE.value


class TestErrorFeedback:
    """Test error feedback generation"""

    def test_error_feedback_compilation_error(self, temp_dir):
        """Test error feedback for compilation errors"""
        strategy = RetryStrategy(max_iterations=3, allow_online=False)
        mock_llm = Mock(spec=OfflineLLM)
        llm_manager = LLMManager(offline_llm=mock_llm, strategy=strategy)
        
        orchestrator = Orchestrator(
            llm_manager=llm_manager,
            output_dir=temp_dir,
        )
        
        verification_result = VerificationResult(
            passed=False,
            error_type=ErrorType.COMPILATION,
            error_messages=["Syntax error on line 10", "Missing semicolon"],
            suggestions=["Check syntax", "Add semicolon"],
        )
        
        feedback = orchestrator._build_error_feedback(verification_result)
        
        assert "COMPILATION" in feedback
        assert "CRITICAL" in feedback
        assert "Syntax error" in feedback
        assert "RECOMMENDED FIXES" in feedback

    def test_error_priority_classification(self, temp_dir):
        """Test error priority classification"""
        strategy = RetryStrategy(max_iterations=3, allow_online=False)
        mock_llm = Mock(spec=OfflineLLM)
        llm_manager = LLMManager(offline_llm=mock_llm, strategy=strategy)
        
        orchestrator = Orchestrator(
            llm_manager=llm_manager,
            output_dir=temp_dir,
        )
        
        assert orchestrator._get_error_priority(ErrorType.SYNTAX) == "CRITICAL"
        assert orchestrator._get_error_priority(ErrorType.COMPILATION) == "CRITICAL"
        assert orchestrator._get_error_priority(ErrorType.LOGIC) == "HIGH"
        assert orchestrator._get_error_priority(ErrorType.TIMING) == "MEDIUM"
