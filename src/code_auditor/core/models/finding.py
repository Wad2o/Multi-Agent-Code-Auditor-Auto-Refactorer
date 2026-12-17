from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from code_auditor.core.models.location import SourceLocation


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Confidence(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Tool(StrEnum):
    BANDIT = "bandit"
    SEMGREP = "semgrep"


class Finding(BaseModel):
    model_config = ConfigDict(frozen=True)

    tool: Tool
    rule_id: str = Field(min_length=1)
    category: str = Field(min_length=1)
    message: str = Field(min_length=1)
    fingerprint: str = Field(min_length=1)
    severity: Severity
    confidence: Confidence
    location: SourceLocation
    symbol_id: str | None = None
