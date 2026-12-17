import tree_sitter_python
from tree_sitter import Language, Node, Parser

from code_auditor.analyzers.treesitter.symbols import find_enclosing_symbol
from code_auditor.core.models.symbol import CodeSymbol

_PYTHON = Language(tree_sitter_python.language())


def _called_name(call: Node) -> str | None:
    """Only `name()` and `self.name()`: other attribute calls are too ambiguous."""
    target = call.child_by_field_name("function")
    if target is not None and target.type == "attribute":
        owner = target.child_by_field_name("object")
        if owner is None or owner.text != b"self":
            return None
        target = target.child_by_field_name("attribute")
    if target is None or target.type != "identifier" or target.text is None:
        return None
    return target.text.decode("utf-8")


def extract_calls(source: bytes, file: str, symbols: list[CodeSymbol]) -> dict[str, set[str]]:
    """Map each symbol_id to the names it calls."""
    calls: dict[str, set[str]] = {}
    stack = [Parser(_PYTHON).parse(source).root_node]
    while stack:
        node = stack.pop()
        stack.extend(node.named_children)
        if node.type != "call":
            continue
        name = _called_name(node)
        caller = find_enclosing_symbol(symbols, file, node.start_point[0] + 1)
        if name is not None and caller is not None:
            calls.setdefault(caller.symbol_id, set()).add(name)
    return calls
