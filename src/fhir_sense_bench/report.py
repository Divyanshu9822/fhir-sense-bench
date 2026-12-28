from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from fhir_sense_bench.dataset import read_key
from fhir_sense_bench.findings import read_findings
from fhir_sense_bench.scoring import Rate, Score, score
from fhir_sense_bench.spec import SEVERITIES, Spec
from fhir_sense_bench.tools import Tool, load_tool

NOTICE = "<!-- Generated from results/ by `fhir-sense-bench docs`. -->"


@dataclass(frozen=True)
class Result:
    tool: Tool
    score: Score


def load_results(split: str, tools: Path, results: Path, data: Path) -> list[Result]:
    key = read_key(data / split)
    loaded = []
    for folder in sorted(path for path in (results / split).iterdir() if path.is_dir()):
        tool = load_tool(tools / f"{folder.name}.yaml")
        clean, changed = (
            tool.interpret(read_findings(folder / f"{copy}.jsonl.gz"))
            for copy in ("clean", "changed")
        )
        loaded.append(Result(tool, score(key, planted=changed, clean=clean)))
    return loaded


def render_results(split: str, spec: Spec, results: list[Result]) -> str:
    names = [result.tool.name for result in results]
    lines = [
        NOTICE,
        "",
        f"# Results: {split} data",
        "",
        "**Found** means the tool reported the planted problem and named it correctly.",
        "**Noticed** means it complained about the record for another reason.",
        "",
        *_split_note(split),
        "## By severity",
        "",
        *_table(
            ["Severity", *names],
            (
                [severity.capitalize(), *(_severity_cell(spec, r, severity) for r in results)]
                for severity in SEVERITIES
            ),
        ),
        "",
        "The brackets hold the 95% range.",
        "",
        "## By error type",
        "",
    ]
    for family, title in spec.families.items():
        rows = (
            [error.title, *(_error_cell(result, error.id) for result in results)]
            for error in spec.error_types.values()
            if error.family == family
        )
        lines += [f"### {title}", "", *_table(["Error", *names], rows), ""]
    lines += _false_alarms(spec, results, names)
    lines += ["## Tools", ""]
    for result in results:
        tool = result.tool
        lines += [
            f"**[{tool.name}]({tool.url})**, {tool.version}. {tool.purpose}",
            "",
            "```",
            tool.command,
            "```",
            "",
        ]
    return "\n".join(lines)


def _split_note(split: str) -> list[str]:
    if split != "dev":
        return []
    return [
        "The author could see this data while writing fhir-sense, so its scores here show what it",
        "covers, not how good it is. The other two tools had no such advantage.",
        "",
    ]


def _false_alarms(spec: Spec, results: list[Result], names: list[str]) -> list[str]:
    flagged_traps = [
        [trap.title, *(_count(result.score.traps[trap.id]) for result in results)]
        for trap in spec.traps.values()
        if any(result.score.traps[trap.id].count for result in results)
    ]
    quiet = len(spec.traps) - len(flagged_traps)
    all_traps = ["All traps", *(_range(_total(r.score.traps.values())) for r in results)]
    untouched = ["Untouched records", *(_count(r.score.untouched_records) for r in results)]
    return [
        "## False alarms",
        "",
        "Lower is better.",
        "",
        *_table(["Believable record", *names], [*flagged_traps, all_traps, untouched]),
        "",
        f"No tool flagged the other {quiet} kinds.",
        "",
    ]


def _severity_cell(spec: Spec, result: Result, severity: str) -> str:
    kinds = [error.id for error in spec.error_types.values() if error.severity == severity]
    return _range(_total(result.score.explained[kind] for kind in kinds))


def _error_cell(result: Result, kind: str) -> str:
    found, flagged = result.score.explained[kind], result.score.flagged[kind]
    noticed = f", {flagged.count} noticed" if flagged.count > found.count else ""
    if kind not in result.tool.explains:
        return f"No check{noticed}"
    return _count(found) + noticed


def _total(rates: Iterable[Rate]) -> Rate:
    rates = list(rates)
    return Rate(sum(rate.count for rate in rates), sum(rate.total for rate in rates))


def _count(rate: Rate) -> str:
    return f"{rate.count:,} of {rate.total:,}"


def _range(rate: Rate) -> str:
    low, high = rate.interval
    return f"{_count(rate)}, {rate.value:.0%} ({low:.0%} to {high:.0%})"


def _table(header: list[str], rows: Iterable[list[str]]) -> list[str]:
    return [f"| {' | '.join(cells)} |" for cells in (header, ["---"] * len(header), *rows)]
