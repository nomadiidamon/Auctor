"""Remove only documentation files recorded by GenerateDocumentation.py."""

from pathlib import Path
import sys

from GenerateDocumentation import MANIFEST, OUTPUT, load_manifest, output_path, verify_owned_files


def remove_generated(output: Path) -> None:
    manifest_path = output / MANIFEST
    files, directories = load_manifest(output)
    if not manifest_path.exists():
        if output.exists():
            raise ValueError(f"No generated documentation manifest found in {output}; nothing removed")
        print("No generated documentation to remove.")
        return
    verify_owned_files(output, files)
    for name in files:
        path = output_path(output, name)
        if path.exists():
            path.unlink()
    manifest_path.unlink()
    paths = [output_path(output, name) for name in directories if name != "."]
    for directory in sorted(paths, key=lambda path: len(path.parts), reverse=True):
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
    if "." in directories and output.is_dir() and not any(output.iterdir()):
        output.rmdir()
    print(f"Removed recorded generated documentation from {output}")


def main() -> int:
    try:
        remove_generated(OUTPUT)
    except (OSError, ValueError) as error:
        print(f"ERROR: Cannot remove generated documentation: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
