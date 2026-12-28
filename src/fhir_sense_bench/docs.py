from fhir_sense_bench.spec import Spec

NOTICE = "<!-- Generated from spec/ by `fhir-sense-bench docs`. -->"
SEES = {
    "record": "One record",
    "patient": "One patient's records",
    "dataset": "All patients",
    "code-table": "A code table",
}


def render_error_types(spec: Spec) -> str:
    lines = [NOTICE, "", "# Error types", ""]
    for family, family_title in spec.families.items():
        lines += [f"## {family_title}", ""]
        lines += ["| Error | Example | Severity | Needs to see | Source |", "|---|---|---|---|---|"]
        lines += [
            f"| {error.title}<br>`{error.id}` | {error.example} | {error.severity} "
            f"| {SEES[error.needs]} | [{error.source}]({spec.sources[error.source].url}) |"
            for error in spec.error_types.values()
            if error.family == family
        ]
        lines.append("")
    return "\n".join(lines)


def render_traps(spec: Spec) -> str:
    lines = [NOTICE, "", "# Traps", ""]
    lines += ["These look wrong but are fine. Flagging one is a false alarm.", ""]
    lines += ["| Trap | Example | Looks like |", "|---|---|---|"]
    lines += [
        f"| {trap.title}<br>`{trap.id}` | {trap.example} "
        f"| {', '.join(f'`{target}`' for target in trap.looks_like)} |"
        for trap in spec.traps.values()
    ]
    return "\n".join([*lines, ""])
