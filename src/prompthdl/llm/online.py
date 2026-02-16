import re
import time
from typing import Optional

from openai import OpenAI, OpenAIError, RateLimitError

from ..core.config import PromptHDLConfig
from ..core.models import CodeArtifact, LLMMode, RequirementSpec
from ..utils.errors import LLMError
from ..utils.logger import get_logger
from .base import LLMInterface
from .prompts import SYSTEM_PROMPT, build_generation_prompt, build_refinement_prompt

logger = get_logger(__name__)


class OnlineLLM(LLMInterface):
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        config: Optional[PromptHDLConfig] = None,
        user_consent: bool = False,
    ):
        if config:
            self.model = model or config.online_model
            self.api_key = api_key or config.openai_api_key
        else:
            self.model = model or "gpt-4"
            self.api_key = api_key

        if not self.api_key:
            raise LLMError(
                "OpenAI API key not provided. Set OPENAI_API_KEY environment variable "
                "or provide via config/CLI argument."
            )

        self.user_consent = user_consent
        self.client = OpenAI(api_key=self.api_key)

        logger.info(f"Initialized OnlineLLM with model: {self.model}")

    def _check_consent(self, prompt_preview: Optional[str] = None):
        """Check and request user consent for online API usage."""
        if not self.user_consent:
            raise LLMError(
                "User consent required for online API usage. "
                "Use --allow-online flag to enable online LLM refinement."
            )

        if prompt_preview and not hasattr(self, "_consent_given"):
            from rich.console import Console
            from rich.panel import Panel

            console = Console()
            console.print()
            console.print(
                Panel(
                    "[yellow]⚠ Online LLM Usage[/yellow]\n\n"
                    "You are about to send data to OpenAI's API.\n\n"
                    "[bold]Data to be transmitted:[/bold]\n"
                    f"• Hardware requirements and specifications\n"
                    f"• Generated Verilog code (for refinement)\n"
                    f"• Compilation/simulation errors\n\n"
                    "[bold]Privacy Notes:[/bold]\n"
                    "• Data will be sent to OpenAI servers\n"
                    "• OpenAI's privacy policy applies\n"
                    "• Do not include sensitive/proprietary information\n\n"
                    f"[dim]Preview: {prompt_preview[:100]}...[/dim]",
                    title="Privacy Notice",
                    border_style="yellow",
                )
            )

            response = input("\nContinue with online API usage? [y/N]: ").strip().lower()
            if response not in ["y", "yes"]:
                raise LLMError("User declined online API usage")

            self._consent_given = True
            logger.info("User consent obtained for online API usage")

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
            
            raise LLMError(
                f"Expected at least 2 Verilog code blocks (design and testbench), "
                f"but found {len(all_modules)}. Response may be malformed."
            )

        design_code = all_modules[0]
        testbench_code = all_modules[1]

        # Heuristic: Identify testbench vs design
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

    def _call_openai(
        self,
        user_prompt: str,
        timeout: Optional[int] = None,
    ) -> str:
        try:
            logger.debug(f"Calling OpenAI API with model {self.model}")
            start_time = time.time()

            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ]

            kwargs = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 4000,
            }

            if timeout:
                kwargs["timeout"] = timeout

            response = self.client.chat.completions.create(**kwargs)

            elapsed = time.time() - start_time
            logger.info(f"OpenAI API call completed in {elapsed:.2f}s")

            if not response.choices:
                raise LLMError("No response choices from OpenAI API")

            content = response.choices[0].message.content
            if not content:
                raise LLMError("Empty response from OpenAI API")

            return content

        except RateLimitError as e:
            logger.error(f"OpenAI rate limit exceeded: {e}")
            raise LLMError(
                "OpenAI rate limit exceeded. Please try again later or check your quota."
            ) from e
        except OpenAIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise LLMError(f"OpenAI API error: {e}") from e
        except (ConnectionError, TimeoutError) as e:
            logger.error(f"Connection/timeout error: {e}")
            raise LLMError(f"Failed to connect to OpenAI: {e}") from e
        except LLMError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling OpenAI: {e}")
            raise LLMError(f"Failed to call OpenAI: {e}") from e

    def generate_code(
        self,
        requirement_spec: RequirementSpec,
        timeout: Optional[int] = None,
    ) -> CodeArtifact:
        from ..parser.validator import RequirementValidator

        preview = f"Module: {requirement_spec.module_name}, Desc: {requirement_spec.description[:100] if requirement_spec.description else 'N/A'}"
        self._check_consent(preview)

        logger.info(f"Generating code for module: {requirement_spec.module_name} (using OpenAI)")

        RequirementValidator.validate_or_raise(requirement_spec)

        user_prompt = build_generation_prompt(requirement_spec)
        logger.debug(f"Generation prompt:\n{user_prompt}")

        start_time = time.time()

        try:
            response_text = self._call_openai(user_prompt, timeout)
            design_code, testbench_code = self._extract_code_blocks(response_text)

            generation_time = time.time() - start_time

            artifact = CodeArtifact(
                design_code=design_code,
                testbench_code=testbench_code,
                llm_mode=LLMMode.ONLINE,
                generation_time=generation_time,
            )

            logger.info(f"Code generation completed in {generation_time:.2f}s (using OpenAI)")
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
        preview = f"Refining {requirement_spec.module_name} - Error: {error_feedback[:100] if error_feedback else 'N/A'}"
        self._check_consent(preview)

        logger.info(f"Refining code for module: {requirement_spec.module_name} (using OpenAI)")

        user_prompt = build_refinement_prompt(
            requirement_spec,
            previous_code.design_code,
            previous_code.testbench_code,
            error_feedback,
        )
        logger.debug(f"Refinement prompt:\n{user_prompt}")

        start_time = time.time()

        try:
            response_text = self._call_openai(user_prompt, timeout)
            design_code, testbench_code = self._extract_code_blocks(response_text)

            generation_time = time.time() - start_time

            artifact = CodeArtifact(
                design_code=design_code,
                testbench_code=testbench_code,
                llm_mode=LLMMode.ONLINE,
                generation_time=generation_time,
            )

            logger.info(f"Code refinement completed in {generation_time:.2f}s (using OpenAI)")
            return artifact

        except LLMError:
            raise
        except Exception as e:
            logger.error(f"Code refinement failed: {e}")
            raise LLMError(f"Code refinement failed: {e}") from e
