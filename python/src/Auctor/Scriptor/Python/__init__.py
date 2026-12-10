"""Python source recognition for in-memory content."""

import ast

TAGS = frozenset({"python", "py", "python3"})


def looks_like(content: str) -> bool:
	"""Return True when content parses as Python and defines or imports something."""
	try:
		tree = ast.parse(content)
	except (SyntaxError, ValueError):
		return False
	definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)
	return any(isinstance(node, definitions) for node in tree.body)


__all__ = ["TAGS", "looks_like"]
