from abc import ABC, abstractmethod
from typing import Optional

from ..core.models import CodeArtifact, RequirementSpec


class LLMInterface(ABC):
    @abstractmethod
    def generate_code(
        self,
        requirement_spec: RequirementSpec,
        timeout: Optional[int] = None,
    ) -> CodeArtifact:
        pass

    @abstractmethod
    def refine_code(
        self,
        requirement_spec: RequirementSpec,
        previous_code: CodeArtifact,
        error_feedback: str,
        timeout: Optional[int] = None,
    ) -> CodeArtifact:
        pass
