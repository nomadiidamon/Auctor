"""Generate the Python documentation using the repository Doxyfile."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "generated"
MANIFEST = ".auctor-generated-documentation.json"
PUBLISHED_LINK = re.compile(rb'href="https://nomadiidamon\.github\.io/Auctor/([^"#?]*)([#?][^"]*)?"')


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def output_path(output: Path, name: str) -> Path:
    relative = PurePosixPath(name)
    if (
        not name
        or "\\" in name
        or relative.is_absolute()
        or any(part in (".", "..") for part in name.split("/"))
        or relative.parts[0] == MANIFEST
        or ":" in name
    ):
        raise ValueError(f"Invalid generated file path: {name!r}")
    path = output.joinpath(*relative.parts)
    if output.is_symlink():
        raise ValueError(f"Generated output directory is a symbolic link: {output}")
    current = output
    for part in relative.parts:
        current = current / part
        if current.is_symlink() or not current.resolve().is_relative_to(output.resolve()):
            raise ValueError(f"Generated output path escapes its directory: {current}")
    return path


def load_manifest(output: Path) -> tuple[dict[str, str], set[str]]:
    if output.is_symlink():
        raise ValueError(f"Generated output directory is a symbolic link: {output}")
    manifest = output / MANIFEST
    if manifest.is_symlink():
        raise ValueError(f"Generated documentation manifest is a symbolic link: {manifest}")
    if not manifest.exists():
        return {}, set()
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"files", "directories"}:
        raise ValueError(f"Invalid generated documentation manifest: {manifest}")
    files = data["files"]
    directories = data["directories"]
    if (
        not isinstance(files, dict)
        or not all(
            isinstance(name, str)
            and isinstance(value, str)
            and len(value) == 64
            and all(char in "0123456789abcdef" for char in value)
            for name, value in files.items()
        )
        or not isinstance(directories, list)
        or not all(isinstance(name, str) for name in directories)
    ):
        raise ValueError(f"Invalid generated documentation manifest: {manifest}")
    for name in files:
        output_path(output, name)
    for name in directories:
        if name != ".":
            output_path(output, name)
    return files, set(directories)


def verify_owned_files(output: Path, files: dict[str, str]) -> None:
    for name, expected in files.items():
        path = output_path(output, name)
        if path.exists() and (not path.is_file() or digest(path) != expected):
            raise ValueError(f"Generated file was modified; preserving it: {path}")


def write_manifest(output: Path, files: dict[str, str], directories: set[str]) -> None:
    temporary_manifest = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output, delete=False) as file:
            temporary_manifest = Path(file.name)
            json.dump({"files": files, "directories": sorted(directories)}, file, indent=2, sort_keys=True)
            file.write("\n")
        os.replace(temporary_manifest, output / MANIFEST)
    finally:
        if temporary_manifest is not None:
            temporary_manifest.unlink(missing_ok=True)


def fix_latex_anchors(latex: Path) -> None:
    """Drop the repeated section anchors that cause duplicate-reference warnings.

    Doxygen emits the same unreferenced ``doc-*-members`` label for every class
    inlined into a group page. Remove the labels and keep each hypertarget once.
    """
    seen: set[str] = set()

    def keep_first(match: re.Match[str]) -> str:
        if match[0] in seen:
            return ""
        seen.add(match[0])
        return match[0]

    for path in latex.glob("*.tex"):
        original = path.read_bytes().decode("utf-8", errors="surrogateescape")
        text = re.sub(r"\\label\{doc-[a-z-]+\}", "", original)
        text = re.sub(r"\\Hypertarget\{[^{}]*_doc-[a-z-]+\}", keep_first, text)
        if text != original:
            path.write_bytes(text.encode("utf-8", errors="surrogateescape"))


def localize_links(html: Path) -> None:
    """Point links to the published site at the matching local pages.

    The sources use published URLs so they work on GitHub and PyPI. Following
    one from a local build would switch to the deployed, possibly older, site.
    Links without a local page are left unchanged.
    """

    def localize(match: re.Match[bytes]) -> bytes:
        name = match[1].decode("utf-8") or "index.html"
        if not (html / name).is_file():
            return match[0]
        return b'href="' + name.encode("utf-8") + (match[2] or b"") + b'"'

    for path in html.glob("*.html"):
        original = path.read_bytes()
        text = PUBLISHED_LINK.sub(localize, original)
        if text != original:
            path.write_bytes(text)


def generate() -> None:
    executable = shutil.which("doxygen")
    if executable is None:
        raise FileNotFoundError("Doxygen was not found on PATH")

    previous, directories = load_manifest(OUTPUT)
    verify_owned_files(OUTPUT, previous)
    with tempfile.TemporaryDirectory(prefix="auctor-doxygen-") as directory:
        staging = Path(directory)
        config = (ROOT / "Doxyfile").read_text(encoding="utf-8")
        config += (
            f'\nOUTPUT_DIRECTORY = "{staging}"\n'
            "INPUT = README.md python/README.md CONTRIBUTING.md CODE_OF_CONDUCT.md docs python/src\n"
            "EXCLUDE += docs/generated\n"
            "HTML_OUTPUT = html\nLATEX_OUTPUT = latex\nRTF_OUTPUT = rtf\n"
            "MAN_OUTPUT = man\nXML_OUTPUT = xml\nDOCBOOK_OUTPUT = docbook\n"
            "SQLITE3_OUTPUT = sqlite3\n"
        )
        subprocess.run([executable, "-"], input=config, text=True, cwd=ROOT, check=True)
        fix_latex_anchors(staging / "latex")
        localize_links(staging / "html")
        generated = {
            path.relative_to(staging).as_posix(): digest(path) for path in staging.rglob("*") if path.is_file()
        }
        for name in generated:
            destination = output_path(OUTPUT, name)
            if destination.exists() and name not in previous:
                raise FileExistsError(f"Refusing to overwrite an unmanaged file: {destination}")

        if not OUTPUT.exists():
            OUTPUT.mkdir(parents=True)
            directories.add(".")
        for name in generated:
            parent = PurePosixPath(name).parent
            for directory in reversed(parent.parents):
                if str(directory) != ".":
                    path = output_path(OUTPUT, directory.as_posix())
                    if not path.exists():
                        path.mkdir()
                        directories.add(directory.as_posix())
            if str(parent) != ".":
                path = output_path(OUTPUT, parent.as_posix())
                if not path.exists():
                    path.mkdir()
                    directories.add(parent.as_posix())
        write_manifest(OUTPUT, {**previous, **generated}, directories)
        for name in generated:
            destination = output_path(OUTPUT, name)
            shutil.copyfile(staging.joinpath(*PurePosixPath(name).parts), destination)
        stale = {name: checksum for name, checksum in previous.items() if name not in generated}
        verify_owned_files(OUTPUT, stale)
        for name in stale:
            output_path(OUTPUT, name).unlink(missing_ok=True)
        write_manifest(OUTPUT, generated, directories)
    print(f"Generated documentation in {OUTPUT}")


def main() -> int:
    try:
        generate()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"ERROR: Cannot generate documentation: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
