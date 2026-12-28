import re

from fhir_sense_bench.findings import RawFinding, read_findings, write_findings
from fhir_sense_bench.runners.cumulus import _findings
from fhir_sense_bench.tools import Tool


def make_tool(**explains):
    patterns = {kind: tuple(map(re.compile, rules)) for kind, rules in explains.items()}
    return Tool("t", "1", "", "", "", patterns)


def test_one_rule_can_explain_several_error_types():
    tool = make_tool(birth=["^date_"], death=["^date_"])
    found = list(tool.interpret([RawFinding("a", "date_in_lifetime", "")]))
    assert [f.error_type for f in found] == ["birth", "death"]


def test_an_unmatched_rule_is_kept_without_an_error_type():
    (found,) = make_tool(birth=["^date_"]).interpret([RawFinding("a", "style", "")])
    assert found.error_type is None


def test_each_failed_part_of_a_cumulus_check_is_separate():
    row = {
        "id": "4bc66144-2613-c1e1-ddd0-389786216af3",
        "valid": False,
        "valid_code": False,
        "valid_status": True,
        "valid_subject": False,
    }
    rules = [finding.rule for finding in _findings("us_core", row)]
    assert rules == ["us_core valid_code", "us_core valid_subject"]


def test_findings_survive_a_round_trip_without_repeats(tmp_path):
    found = RawFinding("a", "rule", "message")
    assert write_findings([found, found], tmp_path / "f.jsonl.gz") == 1
    assert read_findings(tmp_path / "f.jsonl.gz") == [found]
