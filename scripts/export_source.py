"""Create a source-only court predictor ZIP from the reviewed file list."""

import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]

# A new release file requires an explicit list entry. Never walk either the
# checkout or its Git history when deciding which files leave the workspace.
SOURCE_FILES = (
    ".gitattributes",
    ".gitignore",
    "LICENSE",
    "README.md",
    "backend/__init__.py",
    "backend/catalog.py",
    "backend/coordinates.py",
    "backend/domain.py",
    "backend/effects.py",
    "backend/main.py",
    "backend/predictor.py",
    "backend/uncertainty.py",
    "docs/design.md",
    "docs/implementation.md",
    "frontend/index.html",
    "frontend/package-lock.json",
    "frontend/package.json",
    "frontend/src/App.tsx",
    "frontend/src/Map.tsx",
    "frontend/src/ProcessInputs.tsx",
    "frontend/src/Results.tsx",
    "frontend/src/api.ts",
    "frontend/src/domain.test.ts",
    "frontend/src/domain.ts",
    "frontend/src/example.test.ts",
    "frontend/src/example.ts",
    "frontend/src/labels.test.ts",
    "frontend/src/labels.ts",
    "frontend/src/main.tsx",
    "frontend/src/processFields.ts",
    "frontend/src/styles.css",
    "frontend/src/translations.json",
    "frontend/src/uncertainty.test.ts",
    "frontend/src/uncertainty.ts",
    "frontend/tsconfig.json",
    "frontend/vite.config.ts",
    "pyproject.toml",
    "scripts/bundle_runtime.py",
    "scripts/check_runtime.py",
    "scripts/export_catalog.py",
    "scripts/export_source.py",
    "scripts/export_uncertainty.py",
    "scripts/run.py",
    "start.ps1",
    "tests/conftest.py",
    "tests/test_api.py",
    "tests/test_catalog.py",
    "tests/test_coordinates.py",
    "tests/test_domain.py",
    "tests/test_portability.py",
    "tests/test_uncertainty.py",
    "uv.lock",
)


def export_source(destination: Path) -> None:
    contents = BytesIO()
    with ZipFile(contents, "w", compression=ZIP_DEFLATED) as archive:
        for relative in SOURCE_FILES:
            path = ROOT / relative
            if path.resolve() != path or not path.is_file():
                raise ValueError(f"Expected a regular source file at {relative}")
            raw = path.read_bytes()
            raw.decode("utf-8")
            archive.writestr(relative, raw)
    # Assemble in memory so a missing source cannot leave a partial export.
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as stream:
        stream.write(contents.getvalue())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?", default=ROOT / ".cache/court-predictor-source.zip")
    args = parser.parse_args()
    try:
        export_source(args.destination)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Wrote {len(SOURCE_FILES)} source files to {args.destination}")
