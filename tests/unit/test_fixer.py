import json

import pytest

from code_auditor.agents.fixer import FixerError, propose_fix
from code_auditor.core.models.location import SourceLocation
from code_auditor.core.models.symbol import CodeMetrics, CodeSymbol, SymbolKind

SOURCE = "import os\n\ndef read(text):\n    return eval(text)\n"
SYMBOL = CodeSymbol(
    symbol_id="a.py::read",
    name="read",
    kind=SymbolKind.FUNCTION,
    location=SourceLocation(file="a.py", start_line=3, start_column=1, end_line=4, end_column=22),
    metrics=CodeMetrics(
        loc=2, cyclomatic_complexity=1, max_nesting_depth=0, branch_count=0, loop_count=0
    ),
)


class FakeLLM:
    def __init__(self, code: str, imports: list[str] | None = None) -> None:
        self.answer = json.dumps(
            {"new_code": code, "imports": imports or [], "explanation": "safer"}
        )
        self.prompt = ""

    def generate(self, prompt: str, schema: dict[str, object]) -> str:
        self.prompt = prompt
        return self.answer


def test_valid_proposal_and_prompt_only_has_the_function() -> None:
    llm = FakeLLM("def read(text):\n    return ast.literal_eval(text)\n")

    proposal = propose_fix("B307", "Use of eval", SYMBOL, SOURCE, llm)

    assert "literal_eval" in proposal.new_code
    assert "eval(text)" in llm.prompt
    assert "import os" not in llm.prompt


@pytest.mark.parametrize(
    "code",
    [
        "def read(text:\n    pass",
        "def other(text):\n    return text",
        "def read(text):\n    return eval(text)  # nosec",
        "def read(text):\n    return text\nprint('extra')",
        "def read(text):\n    # same code\n    return eval(text)",
    ],
)
def test_bad_proposals_are_rejected(code: str) -> None:
    with pytest.raises(FixerError):
        propose_fix("B307", "Use of eval", SYMBOL, SOURCE, FakeLLM(code))


def test_imports_must_only_be_imports() -> None:
    llm = FakeLLM("def read(text):\n    return text", imports=["print('x')"])

    with pytest.raises(FixerError, match="import statements"):
        propose_fix("B307", "Use of eval", SYMBOL, SOURCE, llm)
