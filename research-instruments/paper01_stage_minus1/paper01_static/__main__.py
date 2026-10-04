"""Write an offline development conformance report outside the repository."""
import argparse
from pathlib import Path
from .conformance import report
from .public import canonical_json


def main():
    from .acceptance import assert_startup_controls, assert_bytecode_controls, loaded_modules
    assert_startup_controls();assert_bytecode_controls();loaded_modules()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=Path("/tmp/paper01-static-conformance.json"))
    args = parser.parse_args()
    destination = args.report.resolve()
    repository = Path(__file__).resolve().parents[3]
    if destination == repository or repository in destination.parents:
        parser.error("report destination must be outside the repository")
    result = report()
    # Exclusive creation prevents overwriting pre-existing evidence or following a raced symlink.
    with destination.open("x", encoding="utf-8") as handle:
        handle.write(canonical_json(result))
    assert_startup_controls();assert_bytecode_controls();loaded_modules()
    print(f"{result['case_count']} cases; {result['mismatch_count']} mismatches; {destination}")
    return 0 if result["case_count"] == 25 and result["mismatch_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
