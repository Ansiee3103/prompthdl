from dataclasses import dataclass, field
from typing import Optional

from ..core.models import CodeArtifact, LLMMode, RequirementSpec
from ..utils.errors import LLMError
from ..utils.logger import get_logger
from .base import LLMInterface

logger = get_logger(__name__)


@dataclass
class RetryHistory:
    iteration: int
    mode: LLMMode
    success: bool
    error_message: Optional[str] = None
    artifact: Optional[CodeArtifact] = None


@dataclass
class RetryStrategy:
    max_iterations: int = 5
    max_offline_attempts: int = 3
    allow_online: bool = False
    current_iteration: int = 0
    current_mode: LLMMode = LLMMode.OFFLINE
    history: list[RetryHistory] = field(default_factory=list)

    def should_continue(self) -> bool:
        return self.current_iteration < self.max_iterations

    def should_escalate_to_online(self) -> bool:
        if not self.allow_online:
            return False
        
        offline_failures = sum(
            1 for h in self.history 
            if h.mode == LLMMode.OFFLINE and not h.success
        )
        
        return offline_failures >= self.max_offline_attempts

    def get_next_mode(self) -> LLMMode:
        if self.should_escalate_to_online():
            logger.info(
                f"Escalating to online LLM after {self.max_offline_attempts} offline failures"
            )
            return LLMMode.ONLINE
        return LLMMode.OFFLINE

    def record_attempt(
        self,
        mode: LLMMode,
        success: bool,
        error_message: Optional[str] = None,
        artifact: Optional[CodeArtifact] = None,
    ):
        self.current_iteration += 1
        self.current_mode = mode
        
        self.history.append(
            RetryHistory(
                iteration=self.current_iteration,
                mode=mode,
                success=success,
                error_message=error_message,
                artifact=artifact,
            )
        )
        
        logger.debug(
            f"Recorded attempt {self.current_iteration}/{self.max_iterations}: "
            f"mode={mode.value}, success={success}"
        )

    def get_summary(self) -> dict:
        offline_attempts = sum(1 for h in self.history if h.mode == LLMMode.OFFLINE)
        online_attempts = sum(1 for h in self.history if h.mode == LLMMode.ONLINE)
        successful_attempts = sum(1 for h in self.history if h.success)
        
        return {
            "total_iterations": self.current_iteration,
            "offline_attempts": offline_attempts,
            "online_attempts": online_attempts,
            "successful_attempts": successful_attempts,
            "final_mode": self.current_mode.value if self.history else None,
            "max_iterations_reached": self.current_iteration >= self.max_iterations,
        }


class LLMManager:
    def __init__(
        self,
        offline_llm: LLMInterface,
        online_llm: Optional[LLMInterface] = None,
        strategy: Optional[RetryStrategy] = None,
    ):
        self.offline_llm = offline_llm
        self.online_llm = online_llm
        self.strategy = strategy or RetryStrategy()
        
        logger.info(
            f"Initialized LLMManager with max_iterations={self.strategy.max_iterations}, "
            f"allow_online={self.strategy.allow_online}"
        )

    def _get_llm(self, mode: LLMMode) -> LLMInterface:
        if mode == LLMMode.ONLINE:
            if not self.online_llm:
                raise LLMError(
                    "Online LLM not configured. Cannot escalate to online mode."
                )
            return self.online_llm
        return self.offline_llm

    def generate_code(
        self,
        requirement_spec: RequirementSpec,
        timeout: Optional[int] = None,
    ) -> CodeArtifact:
        mode = self.strategy.get_next_mode()
        llm = self._get_llm(mode)
        
        try:
            artifact = llm.generate_code(requirement_spec, timeout)
            self.strategy.record_attempt(
                mode=mode,
                success=True,
                artifact=artifact,
            )
            return artifact
        except Exception as e:
            self.strategy.record_attempt(
                mode=mode,
                success=False,
                error_message=str(e),
            )
            raise

    def refine_code(
        self,
        requirement_spec: RequirementSpec,
        previous_code: CodeArtifact,
        error_feedback: str,
        timeout: Optional[int] = None,
    ) -> CodeArtifact:
        mode = self.strategy.get_next_mode()
        llm = self._get_llm(mode)
        
        try:
            artifact = llm.refine_code(
                requirement_spec,
                previous_code,
                error_feedback,
                timeout,
            )
            self.strategy.record_attempt(
                mode=mode,
                success=True,
                artifact=artifact,
            )
            return artifact
        except Exception as e:
            self.strategy.record_attempt(
                mode=mode,
                success=False,
                error_message=str(e),
            )
            raise

    def can_retry(self) -> bool:
        return self.strategy.should_continue()

    def get_statistics(self) -> dict:
        return self.strategy.get_summary()
