import pytest

from code_auditor.core.models.location import SourceLocation
from code_auditor.core.models.symbol import CodeMetrics, CodeSymbol, SymbolKind
from code_auditor.core.patching import apply_patch


def symbol(start: int, end: int) -> CodeSymbol:
    return CodeSymbol(
        symbol_id="a.py::A.read",
        name="A.read",
        kind=SymbolKind.FUNCTION,
        location=SourceLocation(
            file="a.py", start_line=start, start_column=1, end_line=end, end_column=80
        ),
        metrics=CodeMetrics(
            loc=2, cyclomatic_complexity=1, max_nesting_depth=0, branch_count=0, loop_count=0
        ),
    )


def test_replaces_method_keeps_indent_and_adds_import_after_docstring() -> None:
    source = '"""Doc."""\n\nclass A:\n    def read(self, t):\n        return eval(t)\n\nX = 1\n'
    new_code = "def read(self, t):\n    return ast.literal_eval(t)"

    patched = apply_patch(source, symbol(4, 5), new_code, ["import ast"])

    assert patched == (
        '"""Doc."""\nimport ast\n\nclass A:\n    def read(self, t):\n'
        "        return ast.literal_eval(t)\n\nX = 1\n"
    )


@pytest.mark.parametrize("start", [2, 3])
def test_does_not_duplicate_import_or_decorator(start: int) -> None:
    source = "import ast\n@cache\ndef read(t):\n    return eval(t)\n"
    new_code = "@cache\ndef read(t):\n    return ast.literal_eval(t)"

    patched = apply_patch(source, symbol(start, 4), new_code, ["import ast"])

    assert patched == "import ast\n@cache\ndef read(t):\n    return ast.literal_eval(t)\n"
