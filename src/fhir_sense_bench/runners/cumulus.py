import gzip
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

from fhir_sense_bench.findings import RawFinding

TABLE_PREFIX = "data_metrics__q_"
SUMMARY = "_summary"
RECORD_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def run(data: Path, work: Path, program: Path) -> list[RawFinding]:
    ndjson = work / "ndjson"
    ndjson.mkdir(parents=True, exist_ok=True)
    for source in data.glob("*.ndjson.gz"):
        (ndjson / source.stem).write_bytes(gzip.decompress(source.read_bytes()))
    database = work / "cumulus.db"
    database.unlink(missing_ok=True)
    command = [str(program), "build", "--db-type", "duckdb", "--database", str(database)]
    command += ["--load-ndjson-dir", str(ndjson), "--target", "data_metrics"]
    with (work / "log.txt").open("w") as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    return list(read_output(database))


def read_output(database: Path) -> Iterator[RawFinding]:
    import duckdb

    with duckdb.connect(str(database), read_only=True) as connection:
        tables = connection.execute("select table_name from information_schema.tables").fetchall()
        for (table,) in sorted(tables):
            if table.startswith(TABLE_PREFIX) and not table.endswith(SUMMARY):
                result = connection.execute(f'select * from "{table}"')
                columns = [column[0] for column in result.description]
                for values in result.fetchall():
                    row = dict(zip(columns, values, strict=True))
                    yield from _findings(table.removeprefix(TABLE_PREFIX), row)


def _findings(check: str, row: dict) -> Iterator[RawFinding]:
    """Some checks report several failed parts in one row. Each part is its own finding."""
    failed = [name for name, value in row.items() if value is False and name != "valid"]
    parts = sorted([*failed, *(row.get("invalid_fields") or [])])
    message = ", ".join(f"{name}={value}" for name, value in row.items() if name != "id")
    for part in parts or [""]:
        yield RawFinding(
            record_id=RECORD_ID.search(str(row["id"]))[0],
            rule=f"{check} {part}".strip(),
            message=message,
        )
