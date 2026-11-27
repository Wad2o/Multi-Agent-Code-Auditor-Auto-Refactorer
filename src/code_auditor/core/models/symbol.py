from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from code_auditor.core.models.location import SourceLocation


class SymbolKind(StrEnum):
    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"


class CodeMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)

    loc: int = Field(ge=1)
    cyclomatic_complexity: int = Field(ge=0)
    max_nesting_depth: int = Field(ge=0)
    branch_count: int = Field(ge=0)
    loop_count: int = Field(ge=0)


class CodeSymbol(BaseModel):
    model_config = ConfigDict(frozen=True)

    symbol_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    kind: SymbolKind
    location: SourceLocation
    signature: str | None = None
    metrics: CodeMetrics
    language: str = Field(default="python", min_length=1)
