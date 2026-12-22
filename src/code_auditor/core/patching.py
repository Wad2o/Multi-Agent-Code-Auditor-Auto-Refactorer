"""Apply a proposed function to a source text, in memory."""

import ast
import textwrap

from code_auditor.core.models.symbol import CodeSymbol


def _import_position(source: str) -> int:
    """Number of lines before new imports: after the docstring and __future__ imports."""
    position = 0
    for index, node in enumerate(ast.parse(source).body):
        is_docstring = (
            index == 0
            and isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        )
        is_future = isinstance(node, ast.ImportFrom) and node.module == "__future__"
        if not (is_docstring or is_future):
            break
        position = node.end_lineno or position
    return position


def apply_patch(source: str, symbol: CodeSymbol, new_code: str, imports: list[str]) -> str:
    """Return the patched source; decorators above the function are kept."""
    lines = source.splitlines()
    start = symbol.location.start_line - 1
    # The symbol may or may not include its decorators: always start at the def line.
    while not lines[start].lstrip().startswith(("def ", "async def ")):
        start += 1
    first = lines[start]
    indent = first[: len(first) - len(first.lstrip())]
    function = textwrap.indent(textwrap.dedent(new_code).strip("\n"), indent).splitlines()
    # A decorator repeated by the model would be applied twice.
    while function and not function[0].lstrip().startswith(("def ", "async def ")):
        function.pop(0)
    lines[start : symbol.location.end_line] = function
    position = _import_position(source)
    lines[position:position] = [line for line in imports if line not in lines]
    patched = "\n".join(lines) + "\n"
    ast.parse(patched)  # fail loudly rather than return broken code
    return patched
