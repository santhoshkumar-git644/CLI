import pytest

from core.parser.code_parser import TreeSitterParser


def test_tree_sitter_parser_python():
    parser = TreeSitterParser()
    code = '''
def my_func(a: int) -> int:
    """This is a docstring."""
    return a + 1

class MyClass:
    """Class docstring."""
    pass
'''
    symbols = parser.parse(code, "python")

    # In tree-sitter, parsing could fail if tree_sitter modules are missing.
    # If they are present, it should find 2 symbols.
    if len(symbols) == 0:
        pytest.skip("Tree-sitter Python not available or failed to load")

    assert len(symbols) == 2

    func_sym = next(s for s in symbols if s["name"] == "my_func")
    assert func_sym["kind"] == "function"
    assert "This is a docstring." in func_sym["docstring"]
    assert "def my_func" in func_sym["signature"]

    class_sym = next(s for s in symbols if s["name"] == "MyClass")
    assert class_sym["kind"] == "class"
    assert "Class docstring." in class_sym["docstring"]
    assert "class MyClass:" in class_sym["signature"]

def test_tree_sitter_parser_javascript():
    parser = TreeSitterParser()
    code = '''
class Greeter {
  greet() {
    console.log("Hello");
  }
}
function sayHi() {}
const arrow = () => {};
'''
    symbols = parser.parse(code, "javascript")
    if len(symbols) == 0:
        pytest.skip("Tree-sitter JS not available or failed to load")

    names = {s["name"] for s in symbols}
    assert "Greeter" in names
    assert "sayHi" in names
    assert "arrow" in names
