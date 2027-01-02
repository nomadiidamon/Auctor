## @file python/src/Auctor/Scriptor/Python/__init__.py
## @ingroup python_scriptor_python
## @brief Python source recognition for in-memory content.

"""Python source recognition for in-memory content."""

import ast

## @brief Python language tags recognized by Scriptor.
## @ingroup python_scriptor_python
TAGS = frozenset({"python", "py", "python3"})


## @ingroup python_scriptor_python
def looks_like(content: str) -> bool:
    """Return True when content parses as Python and defines or imports something.

    Invalid syntax returns False. An unsupported content type raises `TypeError`.
    """
    try:
        tree = ast.parse(content)
    except (SyntaxError, ValueError):
        return False
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)
    return any(isinstance(node, definitions) for node in tree.body)


__all__ = ["TAGS", "looks_like"]
