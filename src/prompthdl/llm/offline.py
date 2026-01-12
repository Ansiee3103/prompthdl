import re
import time
from typing import Optional

import ollama

from ..core.config import PromptHDLConfig
from ..core.models import CodeArtifact, LLMMode, RequirementSpec
from ..utils.errors import LLMError
from ..utils.logger import get_logger
from .base import LLMInterface
from .prompts import SYSTEM_PROMPT, build_generation_prompt, build_refinement_prompt

logger = get_logger(__name__)


class OfflineLLM(LLMInterface):
    def __init__(
        self,
        model: Optional[str] = None,
        host: Optional[str] = None,
        config: Optional[PromptHDLConfig] = None,
    ):
        if config:
            self.model = model or config.offline_model
            self.host = host or config.ollama_host
        else:
            self.model = model or "codellama:7b:6.7b"
            self.host = host

        logger.info(f"Initialized OfflineLLM with model: {self.model}")

    def _extract_code_blocks(self, response_text: str) -> tuple[str, str]:
        # First, find markdown code blocks
        markdown_blocks = re.findall(
            r"```(?:verilog)?\s*(.*?)```",
            response_text,
            re.DOTALL | re.IGNORECASE,
        )

        all_modules = []
        for block in markdown_blocks:
            # Search for module...endmodule patterns within each block
            modules_in_block = re.findall(
                r"(module\s+[a-zA-Z_][a-zA-Z0-9_]*.*?\s+endmodule)",
                block,
                re.DOTALL | re.IGNORECASE,
            )
            if modules_in_block:
                all_modules.extend([m.strip() for m in modules_in_block])
            else:
                # If no explicit module found, check if it's raw Verilog
                clean_block = block.strip()
                if clean_block:
                    all_modules.append(clean_block)

        # Fallback: if no markdown blocks found, try searching the whole text
        if not all_modules:
            all_modules = re.findall(
                r"(module\s+[a-zA-Z_][a-zA-Z0-9_]*.*?\s+endmodule)",
                response_text,
                re.DOTALL | re.IGNORECASE,
            )
            all_modules = [m.strip() for m in all_modules]

        if len(all_modules) < 2:
            # If we still have only one, but it's a valid module, maybe we're missing the testbench
            if len(all_modules) == 1:
                logger.warning("Found only one Verilog module. Testbench might be missing or merged.")
            
            logger.debug(f"Failed to extract 2 modules. Raw response:\n{response_text}")
            raise LLMError(
                f"Expected at least 2 Verilog code blocks (design and testbench), "
                f"but found {len(all_modules)}. Response may be malformed."
            )

        design_code = all_modules[0]
        testbench_code = all_modules[1]

        # Heuristic: Identify testbench vs design
        # Testbenches typically contain $dumpvars, $finish, or have 'tb' in module name
        is_0_tb = any(x in all_modules[0].lower() for x in ["$dumpvars", "_tb", "testbench"])
        is_1_tb = any(x in all_modules[1].lower() for x in ["$dumpvars", "_tb", "testbench"])

        if is_0_tb and not is_1_tb:
            # Swap them
            design_code, testbench_code = all_modules[1], all_modules[0]
            logger.debug("Swapped blocks: identified block 0 as testbench")

        logger.debug(
            f"Extracted design code ({len(design_code)} chars) "
            f"and testbench code ({len(testbench_code)} chars)"
        )

        if len(all_modules) > 2:
            logger.info(f"Found {len(all_modules)} modules, using best candidates for design and testbench")

        return design_code, testbench_code

    def _call_ollama(
        self,
        user_prompt: str,
        timeout: Optional[int] = None,
    ) -> str:
        try:
            logger.debug(f"Calling Ollama API with model {self.model}")
            start_time = time.time()

            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ]

            options = {}
            if timeout:
                options["timeout"] = timeout

            if self.host:
                client = ollama.Client(host=self.host)
                response = client.chat(model=self.model, messages=messages)
            else:
                response = ollama.chat(model=self.model, messages=messages)

            elapsed = time.time() - start_time
            logger.info(f"Ollama API call completed in {elapsed:.2f}s")

            if not response or "message" not in response:
                raise LLMError("Invalid response from Ollama API")

            content = response["message"].get("content", "")
            if not content:
                raise LLMError("Empty response from Ollama API")

            return content

        except Exception as e:
            logger.error(f"Error calling Ollama: {e}")
            if isinstance(e, LLMError):
                raise
            raise LLMError(f"Failed to call Ollama: {e}") from e

    def generate_code(
        self,
        requirement_spec: RequirementSpec,
        timeout: Optional[int] = None,
    ) -> CodeArtifact:
        from ..parser.validator import RequirementValidator

        logger.info(f"Generating code for module: {requirement_spec.module_name}")

        RequirementValidator.validate_or_raise(requirement_spec)

        user_prompt = build_generation_prompt(requirement_spec)
        logger.debug(f"Generation prompt:\n{user_prompt}")

        start_time = time.time()

        try:
            response_text = self._call_ollama(user_prompt, timeout)
            design_code, testbench_code = self._extract_code_blocks(response_text)

            generation_time = time.time() - start_time

            artifact = CodeArtifact(
                design_code=design_code,
                testbench_code=testbench_code,
                llm_mode=LLMMode.OFFLINE,
                generation_time=generation_time,
            )

            logger.info(f"Code generation completed in {generation_time:.2f}s")
            return artifact

        except LLMError:
            raise
        except Exception as e:
            logger.error(f"Code generation failed: {e}")
            raise LLMError(f"Code generation failed: {e}") from e

    def refine_code(
        self,
        requirement_spec: RequirementSpec,
        previous_code: CodeArtifact,
        error_feedback: str,
        timeout: Optional[int] = None,
    ) -> CodeArtifact:
        logger.info(f"Refining code for module: {requirement_spec.module_name}")

        user_prompt = build_refinement_prompt(
            requirement_spec,
            previous_code.design_code,
            previous_code.testbench_code,
            error_feedback,
        )
        logger.debug(f"Refinement prompt:\n{user_prompt}")

        start_time = time.time()

        try:
            response_text = self._call_ollama(user_prompt, timeout)
            design_code, testbench_code = self._extract_code_blocks(response_text)

            generation_time = time.time() - start_time

            artifact = CodeArtifact(
                design_code=design_code,
                testbench_code=testbench_code,
                llm_mode=LLMMode.OFFLINE,
                generation_time=generation_time,
            )

            logger.info(f"Code refinement completed in {generation_time:.2f}s")
            return artifact

        except LLMError:
            raise
        except Exception as e:
            logger.error(f"Code refinement failed: {e}")
            raise LLMError(f"Code refinement failed: {e}") from e
