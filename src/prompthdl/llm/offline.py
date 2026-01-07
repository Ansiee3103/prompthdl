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
            self.model = model or "deepseek-coder:6.7b"
            self.host = host
        
        logger.info(f"Initialized OfflineLLM with model: {self.model}")

    def _extract_code_blocks(self, response_text: str) -> tuple[str, str]:
        code_blocks = re.findall(
            r"```(?:verilog)?\s*(.*?)```",
            response_text,
            re.DOTALL | re.IGNORECASE,
        )

        if len(code_blocks) < 2:
            raise LLMError(
                f"Expected at least 2 Verilog code blocks (design and testbench), "
                f"but found {len(code_blocks)}. Response may be malformed."
            )

        design_code = code_blocks[0].strip()
        testbench_code = code_blocks[1].strip()

        if not design_code or not testbench_code:
            raise LLMError("Extracted code blocks are empty")

        logger.debug(
            f"Extracted design code ({len(design_code)} chars) "
            f"and testbench code ({len(testbench_code)} chars)"
        )
        
        if len(code_blocks) > 2:
            logger.info(f"Found {len(code_blocks)} code blocks, using first 2")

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

            kwargs = {"model": self.model, "messages": messages}
            if self.host:
                kwargs["host"] = self.host

            response = ollama.chat(**kwargs)

            elapsed = time.time() - start_time
            logger.info(f"Ollama API call completed in {elapsed:.2f}s")

            if not response or "message" not in response:
                raise LLMError("Invalid response from Ollama API")

            content = response["message"].get("content", "")
            if not content:
                raise LLMError("Empty response from Ollama API")

            return content

        except ollama.ResponseError as e:
            logger.error(f"Ollama API error: {e}")
            raise LLMError(f"Ollama API error: {e}") from e
        except (ConnectionError, TimeoutError) as e:
            logger.error(f"Connection/timeout error: {e}")
            raise LLMError(f"Failed to connect to Ollama: {e}") from e
        except KeyError as e:
            logger.error(f"Invalid response format: {e}")
            raise LLMError(f"Invalid response format from Ollama: {e}") from e
        except LLMError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling Ollama: {e}")
            raise LLMError(f"Failed to call Ollama: {e}") from e

    def generate_code(
        self,
        requirement_spec: RequirementSpec,
        timeout: Optional[int] = None,
    ) -> CodeArtifact:
        from ..parser.validator import RequirementValidator
        
        logger.info(
            f"Generating code for module: {requirement_spec.module_name}"
        )
        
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

            logger.info(
                f"Code generation completed in {generation_time:.2f}s"
            )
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
        logger.info(
            f"Refining code for module: {requirement_spec.module_name}"
        )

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

            logger.info(
                f"Code refinement completed in {generation_time:.2f}s"
            )
            return artifact

        except LLMError:
            raise
        except Exception as e:
            logger.error(f"Code refinement failed: {e}")
            raise LLMError(f"Code refinement failed: {e}") from e
