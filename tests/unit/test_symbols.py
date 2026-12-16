from code_auditor.analyzers.treesitter.symbols import extract_symbols, find_enclosing_symbol
from code_auditor.core.models.symbol import SymbolKind

SOURCE = b"""password = "x"


class Calc:
    @staticmethod
    def run(items):
        for item in items:
            if item and item > 0:
                eval(item)
"""


def test_extracts_class_and_method() -> None:
    symbols = extract_symbols(SOURCE, "app.py")
    assert [(s.name, s.kind) for s in symbols] == [
        ("Calc", SymbolKind.CLASS),
        ("Calc.run", SymbolKind.METHOD),
    ]


def test_method_metrics() -> None:
    metrics = extract_symbols(SOURCE, "app.py")[1].metrics
    assert metrics.cyclomatic_complexity == 4  # 1 + for + if + and
    assert metrics.max_nesting_depth == 2
    assert metrics.branch_count == 1
    assert metrics.loop_count == 1


def test_smallest_enclosing_symbol_wins() -> None:
    symbols = extract_symbols(SOURCE, "app.py")
    found = find_enclosing_symbol(symbols, "app.py", 9)
    assert found is not None
    assert found.symbol_id == "app.py::Calc.run"


def test_decorator_line_belongs_to_method() -> None:
    found = find_enclosing_symbol(extract_symbols(SOURCE, "app.py"), "app.py", 5)
    assert found is not None
    assert found.name == "Calc.run"


def test_module_level_line_has_no_symbol() -> None:
    assert find_enclosing_symbol(extract_symbols(SOURCE, "app.py"), "app.py", 1) is None
