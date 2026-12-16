from collections import Counter
from collections.abc import Iterator

import tree_sitter_python
from tree_sitter import Language, Node, Parser

from code_auditor.core.models.location import SourceLocation
from code_auditor.core.models.symbol import CodeMetrics, CodeSymbol, SymbolKind

_PYTHON = Language(tree_sitter_python.language())
_DEFINITIONS = {"function_definition", "class_definition"}
_BRANCHES = {"if_statement", "elif_clause", "case_clause", "conditional_expression"}
_LOOPS = {"for_statement", "while_statement"}
_OTHER_DECISIONS = {"except_clause", "boolean_operator", "for_in_clause", "if_clause"}
_NESTING = _LOOPS | {"if_statement", "try_statement", "with_statement", "match_statement"}


def _walk(node: Node, depth: int = 0) -> Iterator[tuple[Node, int]]:
    """Yield the nodes of one symbol, without entering nested definitions."""
    for child in node.named_children:
        if child.type in _DEFINITIONS or child.type == "decorated_definition":
            continue
        child_depth = depth + (child.type in _NESTING)
        yield child, child_depth
        yield from _walk(child, child_depth)


def _metrics(node: Node) -> CodeMetrics:
    types: Counter[str] = Counter()
    max_depth = 0
    for child, depth in _walk(node):
        types[child.type] += 1
        max_depth = max(max_depth, depth)
    branches = sum(types[t] for t in _BRANCHES)
    loops = sum(types[t] for t in _LOOPS)
    others = sum(types[t] for t in _OTHER_DECISIONS)
    return CodeMetrics(
        loc=node.end_point[0] - node.start_point[0] + 1,
        cyclomatic_complexity=1 + branches + loops + others,
        max_nesting_depth=max_depth,
        branch_count=branches,
        loop_count=loops,
    )


def _definitions(node: Node, prefix: str, in_class: bool) -> Iterator[tuple[Node, str, SymbolKind]]:
    for child in node.named_children:
        name_node = child.child_by_field_name("name") if child.type in _DEFINITIONS else None
        if name_node is None or name_node.text is None:
            yield from _definitions(child, prefix, in_class)
            continue
        name = prefix + name_node.text.decode("utf-8")
        is_class = child.type == "class_definition"
        if is_class:
            kind = SymbolKind.CLASS
        else:
            kind = SymbolKind.METHOD if in_class else SymbolKind.FUNCTION
        yield child, name, kind
        yield from _definitions(child, f"{name}.", is_class)


def extract_symbols(source: bytes, file: str) -> list[CodeSymbol]:
    tree = Parser(_PYTHON).parse(source)
    symbols: list[CodeSymbol] = []
    seen: Counter[str] = Counter()
    for node, name, kind in _definitions(tree.root_node, "", False):
        # decorators belong to the symbol: a finding can be on a decorator line
        parent = node.parent
        outer = parent if parent is not None and parent.type == "decorated_definition" else node
        seen[name] += 1
        suffix = f"#{seen[name]}" if seen[name] > 1 else ""
        symbols.append(
            CodeSymbol(
                symbol_id=f"{file}::{name}{suffix}",
                name=name,
                kind=kind,
                location=SourceLocation(
                    file=file,
                    start_line=outer.start_point[0] + 1,
                    start_column=outer.start_point[1] + 1,
                    end_line=outer.end_point[0] + 1,
                    end_column=outer.end_point[1] + 1,
                ),
                metrics=_metrics(node),
            )
        )
    return symbols


def find_enclosing_symbol(symbols: list[CodeSymbol], file: str, line: int) -> CodeSymbol | None:
    """Return the smallest symbol containing the line, or None for module-level code."""
    matches = [
        s
        for s in symbols
        if s.location.file == file and s.location.start_line <= line <= s.location.end_line
    ]
    return min(matches, key=lambda s: s.location.end_line - s.location.start_line, default=None)
