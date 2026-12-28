import argparse
import sys
from pathlib import Path
from random import Random

from fhir_sense_bench.build import open_plan, plant_all
from fhir_sense_bench.dataset import write_key, write_records
from fhir_sense_bench.docs import render_error_types, render_traps
from fhir_sense_bench.findings import write_findings
from fhir_sense_bench.planting import PLANS, RESERVED
from fhir_sense_bench.population import choose_patients, load_population
from fhir_sense_bench.report import load_results, render_results
from fhir_sense_bench.runners import cumulus, fhir_sense, hl7_validator
from fhir_sense_bench.spec import SpecError, load_all_specs

COPIES = ("clean", "changed")


def main() -> int:
    args = _parser().parse_args()
    if args.command == "build":
        return _build(args)
    if args.command == "run":
        return _run(args)
    return _check_spec(args)


def _run(args: argparse.Namespace) -> int:
    name = args.name or args.tool
    for copy in COPIES:
        data, work = args.data / copy, args.work / args.data.name / name / copy
        if args.tool == "hl7-validator":
            found = hl7_validator.run(data, work, args.program, args.workers, args.heap)
        else:
            runner = {"cumulus": cumulus, "fhir-sense": fhir_sense}[args.tool]
            found = runner.run(data, work, args.program)
        count = write_findings(found, args.results / args.data.name / name / f"{copy}.jsonl.gz")
        print(f"{args.tool}, {copy} copy: {count} findings.", flush=True)
    return 0


def _build(args: argparse.Namespace) -> int:
    rng = Random(args.seed)
    charts = choose_patients(
        load_population(args.synthea),
        args.patients,
        args.per_group,
        args.max_results,
        rng,
        RESERVED.get(args.plan),
    )
    write_records(charts, args.out / "clean")
    changes = plant_all(
        PLANS[args.plan](charts) if args.plan else open_plan(), charts, args.per_type, rng
    )
    total = write_records(charts, args.out / "changed")
    write_key(changes, total, args.out)
    print(f"{len(charts)} patients, {total} records, {len(changes)} planted changes.")
    return 0


def _check_spec(args: argparse.Namespace) -> int:
    try:
        specs = load_all_specs(args.spec)
    except SpecError as error:
        print(f"Spec problem: {error}", file=sys.stderr)
        return 1

    spec = specs["open"]
    pages = {
        args.docs / "error-types.md": render_error_types(spec),
        args.docs / "traps.md": render_traps(spec),
    }
    for split in sorted(path.name for path in args.results.iterdir()):
        results = load_results(split, args.tools, args.results, args.data_sets)
        pages[args.docs / f"results-{split}.md"] = render_results(
            split, specs.get(split, spec), results
        )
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
    parser.add_argument("--tools", type=Path, default=Path("tools"))
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--data-sets", type=Path, default=Path("data"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="validate the spec and the generated pages")
    commands.add_parser("docs", help="write the generated pages")
    build = commands.add_parser("build", help="plant changes in Synthea patients")
    build.add_argument("synthea", type=Path, help="folder with Synthea bulk NDJSON files")
    build.add_argument("out", type=Path)
    build.add_argument("--seed", type=int, required=True)
    build.add_argument("--plan", choices=PLANS, help="plant these kinds instead of the open ones")
    build.add_argument("--per-type", type=int, default=10)
    build.add_argument("--patients", type=int, default=150)
    build.add_argument("--per-group", type=int, default=32)
    build.add_argument("--max-results", type=int, default=300)
    run = commands.add_parser("run", help="run a tool on both copies of a data set")
    run.add_argument("tool", choices=["hl7-validator", "cumulus", "fhir-sense"])
    run.add_argument("data", type=Path)
    run.add_argument("--program", type=Path, required=True, help="path to the jar or command")
    run.add_argument("--name", help="folder for the results, if not the tool")
    run.add_argument("--work", type=Path, default=Path("work"))
    run.add_argument("--workers", type=int, default=3)
    run.add_argument("--heap", default="2500m", help="memory for each validator process")
    return parser


def _read(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.exists() else None
