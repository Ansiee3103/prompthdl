class PromptHDLError(Exception):
    """Base exception for all PromptHDL errors"""

    pass


class ConfigurationError(PromptHDLError):
    """Raised when there's a configuration error"""

    pass


class DependencyError(PromptHDLError):
    """Raised when a required dependency is missing"""

    pass


class ParsingError(PromptHDLError):
    """Raised when natural language parsing fails"""

    pass


class ValidationError(PromptHDLError):
    """Raised when requirement validation fails"""

    pass


class LLMError(PromptHDLError):
    """Base exception for LLM-related errors"""

    pass


class OfflineLLMError(LLMError):
    """Raised when offline LLM (Ollama) encounters an error"""

    pass


class OnlineLLMError(LLMError):
    """Raised when online LLM (OpenAI) encounters an error"""

    pass


class LLMTimeoutError(LLMError):
    """Raised when LLM request times out"""

    pass


class CodeGenerationError(PromptHDLError):
    """Raised when code generation fails"""

    pass


class CompilationError(PromptHDLError):
    """Raised when Verilog compilation fails"""

    def __init__(self, message: str, errors: list[str] = None, stderr: str = ""):
        super().__init__(message)
        self.errors = errors or []
        self.stderr = stderr


class SimulationError(PromptHDLError):
    """Raised when simulation fails"""

    def __init__(self, message: str, stderr: str = "", timeout: bool = False):
        super().__init__(message)
        self.stderr = stderr
        self.timeout = timeout


class VerificationError(PromptHDLError):
    """Raised when verification fails"""

    def __init__(self, message: str, error_type: str = None, suggestions: list[str] = None):
        super().__init__(message)
        self.error_type = error_type
        self.suggestions = suggestions or []


class FileIOError(PromptHDLError):
    """Raised when file I/O operations fail"""

    pass


class VCDParsingError(PromptHDLError):
    """Raised when VCD file parsing fails"""

    pass


class MaxIterationsExceededError(PromptHDLError):
    """Raised when maximum refinement iterations are exceeded"""

    def __init__(self, iterations: int):
        super().__init__(f"Maximum iterations ({iterations}) exceeded without success")
        self.iterations = iterations
