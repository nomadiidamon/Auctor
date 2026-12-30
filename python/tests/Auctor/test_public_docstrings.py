import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "python" / "src" / "Auctor"


def _public_declarations():
    for path in sorted(SOURCE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                if not node.name.startswith("_"):
                    yield path, node, ast.get_docstring(node)
                for member in node.body:
                    if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if not member.name.startswith("_"):
                            yield path, member, ast.get_docstring(member)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not node.name.startswith("_") and not path.name.startswith("_"):
                    yield path, node, ast.get_docstring(node)


def test_public_classes_and_functions_have_complete_docstrings():
    failures = []
    seen = set()
    for path, declaration, docstring in _public_declarations():
        identity = (path, declaration.lineno, declaration.name)
        if identity in seen:
            continue
        seen.add(identity)
        if not docstring:
            failures.append(f"{path.relative_to(SOURCE)}:{declaration.lineno} {declaration.name}: missing docstring")
            continue

        if isinstance(declaration, (ast.FunctionDef, ast.AsyncFunctionDef)):
            raises = any(isinstance(child, ast.Raise) for child in ast.walk(declaration))
            lowered = docstring.lower()
            if raises and not any(word in lowered for word in ("raise", "raises", "error", "failure")):
                failures.append(
                    f"{path.relative_to(SOURCE)}:{declaration.lineno} "
                    f"{declaration.name}: exception behavior not documented"
                )

            if declaration.returns is not None:
                return_name = ast.unparse(declaration.returns).lower()
                if return_name not in ("none", "noreturn") and "return" not in docstring.lower():
                    failures.append(
                        f"{path.relative_to(SOURCE)}:{declaration.lineno} "
                        f"{declaration.name}: return value not documented"
                    )

    assert not failures, "\n".join(failures)
