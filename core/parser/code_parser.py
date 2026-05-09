"""
TreeSitter code parser to extract semantic symbols for Code Intelligence.
"""
from __future__ import annotations

import logging
from typing import Any, Protocol

log = logging.getLogger(__name__)


class CodeParserProtocol(Protocol):
    """Protocol for AST-based code parsing."""

    def parse(self, code: str, language: str) -> list[dict[str, Any]]:
        """Parse source code and return extracted symbols.

        Returns:
            List of dicts, each with keys:
            - name: str (e.g. "MyClass", "my_func")
            - kind: str ("class" or "function")
            - line_start: int (1-indexed)
            - line_end: int (1-indexed)
            - docstring: str
            - signature: str (the raw text of the definition)
        """
        ...


class TreeSitterParser:
    """Extracts classes, functions, and docstrings using tree-sitter."""

    def __init__(self) -> None:
        self._parsers = {}
        self._queries = {}

        try:
            import tree_sitter
            import tree_sitter_javascript
            import tree_sitter_python

            # Python setup
            py_lang = tree_sitter.Language(tree_sitter_python.language())
            self._parsers['python'] = tree_sitter.Parser(py_lang)
            # Query extracts classes and functions, capturing their names and optionally docstrings.
            self._queries['python'] = tree_sitter.Query(py_lang, """
                (class_definition
                    name: (identifier) @class.name
                    body: (block . (expression_statement (string) @class.docstring))?
                ) @class.def

                (function_definition
                    name: (identifier) @function.name
                    body: (block . (expression_statement (string) @function.docstring))?
                ) @function.def
            """)

            # JS setup
            js_lang = tree_sitter.Language(tree_sitter_javascript.language())
            self._parsers['javascript'] = tree_sitter.Parser(js_lang)
            self._queries['javascript'] = tree_sitter.Query(js_lang, """
                (class_declaration name: (identifier) @class.name) @class.def
                (function_declaration name: (identifier) @function.name) @function.def
                (lexical_declaration (variable_declarator name: (identifier) @function.name value: [(arrow_function) (function_expression)])) @function.def
            """)
        except ImportError as e:
            log.warning("Tree-sitter not fully installed: %s. Code parsing will be disabled.", e)

    def _normalize_language(self, language: str) -> str:
        lang = language.lower()
        if lang in ('py', 'python'):
            return 'python'
        if lang in ('js', 'javascript', 'ts', 'typescript'):
            return 'javascript'
        return lang

    def parse(self, code: str, language: str) -> list[dict[str, Any]]:
        """Parse code and return a list of symbols."""
        lang = self._normalize_language(language)
        if lang not in self._parsers:
            return []

        parser = self._parsers[lang]
        query = self._queries[lang]

        code_bytes = code.encode("utf-8")
        try:
            tree = parser.parse(code_bytes)
        except Exception as e:
            log.error("Failed to parse %s code: %s", lang, e)
            return []

        results = []
        try:
            import tree_sitter
            if hasattr(tree_sitter, "QueryCursor"):
                matches = tree_sitter.QueryCursor(query).matches(tree.root_node)
            else:
                matches = query.matches(tree.root_node)
        except Exception as e:
            log.error("Failed to execute tree-sitter query: %s", e)
            return []

        for match in matches:
            # Depending on tree-sitter bindings version, match is either:
            # (pattern_index, {"capture_name": [nodes]}) or just the dict, or a list of tuples.
            captures = match[1] if isinstance(match, tuple) else match

            # Unpack list values if the binding returns lists
            c_dict = {}
            if isinstance(captures, dict):
                for k, v in captures.items():
                    if isinstance(v, list) and v:
                        c_dict[k] = v[0]
                    else:
                        c_dict[k] = v
            elif isinstance(captures, list):
                for node, name in captures:
                    c_dict[name] = node

            is_class = "class.def" in c_dict
            is_func = "function.def" in c_dict

            if not is_class and not is_func:
                continue

            prefix = "class" if is_class else "function"
            def_node = c_dict.get(f"{prefix}.def")
            name_node = c_dict.get(f"{prefix}.name")
            doc_node = c_dict.get(f"{prefix}.docstring")

            if not def_node or not name_node:
                continue

            name = code_bytes[name_node.start_byte:name_node.end_byte].decode("utf-8", errors="replace")
            signature = code_bytes[def_node.start_byte:def_node.end_byte].decode("utf-8", errors="replace")
            docstring = ""
            if doc_node:
                docstring = code_bytes[doc_node.start_byte:doc_node.end_byte].decode("utf-8", errors="replace")

            results.append({
                "name": name,
                "kind": prefix,
                "line_start": def_node.start_point[0] + 1,  # tree-sitter points are 0-indexed
                "line_end": def_node.end_point[0] + 1,
                "signature": signature,
                "docstring": docstring.strip('''"\' \t\n'''),
            })

        # Deduplicate (sometimes tree-sitter queries can yield duplicate matches depending on pattern)
        seen = set()
        unique_results = []
        for r in results:
            key = (r["name"], r["line_start"])
            if key not in seen:
                seen.add(key)
                unique_results.append(r)

        return unique_results
