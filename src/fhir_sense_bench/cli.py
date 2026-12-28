import argparse
import sys
from pathlib import Path

from fhir_sense_bench.docs import render_error_types, render_traps
from fhir_sense_bench.spec import SpecError, load_spec


def main() -> int:
    args = _parser().parse_args()
    try:
        spec = load_spec(args.spec)
    except SpecError as error:
        print(f"Spec problem: {error}", file=sys.stderr)
        return 1

    pages = {
        args.docs / "error-types.md": render_error_types(spec),
        args.docs / "traps.md": render_traps(spec),
    }
    if args.command == "docs":
        for path, content in pages.items():
            path.write_text(content, encoding="utf-8")
        return 0

    stale = [path for path, content in pages.items() if _read(path) != content]
    for path in stale:
        print(f"Out of date: {path}. Run `fhir-sense-bench docs`.", file=sys.stderr)
    if not stale:
        print(f"{len(spec.error_types)} error types and {len(spec.traps)} traps are valid.")
    return int(bool(stale))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fhir-sense-bench")
    parser.add_argument("--spec", type=Path, default=Path("spec"))
    parser.add_argument("--docs", type=Path, default=Path("docs"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="validate the spec and the generated pages")
    commands.add_parser("docs", help="write the generated pages")
    return parser


def _read(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.exists() else None
