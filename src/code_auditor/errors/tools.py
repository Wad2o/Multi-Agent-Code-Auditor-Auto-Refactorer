class ToolError(RuntimeError):
    """Base exception for external-tool failures."""


class ToolNotFoundError(ToolError):
    """Raised when an external tool executable cannot be found."""


class ToolExecutionError(ToolError):
    """Raised when an external tool exits unsuccessfully."""


class ToolTimeoutError(ToolExecutionError):
    """Raised when an external tool exceeds its timeout."""


class ToolOutputError(ToolError):
    """Raised when an external tool returns invalid output."""
