from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceLocation(BaseModel):
    model_config = ConfigDict(frozen=True)

    file: str = Field(min_length=1)
    start_line: int = Field(ge=1)
    start_column: int = Field(ge=1)
    end_line: int = Field(ge=1)
    end_column: int = Field(ge=1)

    @model_validator(mode="after")
    def check_order(self) -> "SourceLocation":
        if self.start_line > self.end_line:
            raise ValueError("end must be >= start")
        if self.start_line == self.end_line and self.start_column > self.end_column:
            raise ValueError("end must be >= start")
        return self
