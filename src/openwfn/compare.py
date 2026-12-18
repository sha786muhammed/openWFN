"""Compare same-spin frontier energies across files without combining spin channels."""

import argparse
import csv
import math
import sys
from pathlib import Path

from openwfn.api import load

COLUMNS = (
    "input",
    "sha256",
    "spin",
    "homo_hartree",
    "lumo_hartree",
    "gap_ev",
    "status",
    "warnings",
)


def compare(paths):
    """Yield one row per spin or one diagnostic row per unavailable input."""
    for path in map(Path, paths):
        # Keep directory names private and prevent spreadsheet formula evaluation.
        name = path.name
        if name.lstrip().startswith(("=", "+", "-", "@")) or name.startswith(("\t", "\r", "\n")):
            name = "'" + name
        if not path.is_file():
            yield (name, "", "", "", "", "", "missing-or-not-file", "")
            continue
        try:
            if path.stat().st_size == 0:
                yield (name, "", "", "", "", "", "empty-file", "")
                continue
            result = load(path).orbitals("all")
            if result.status != "success":
                yield (
                    name,
                    result.provenance.get("input_sha256", ""),
                    "",
                    "",
                    "",
                    "",
                    "frontier-unavailable",
                    len(result.warnings),
                )
                continue
            rows = []
            for key in ("alpha", "beta"):
                channel = result.data.get(key)
                if channel is None:
                    continue
                values = [channel[k] for k in ("homo_hartree", "lumo_hartree", "gap_ev")]
                if not all(math.isfinite(x) for x in values):
                    raise ValueError("Incomplete frontier energies")
                rows.append(
                    (
                        name,
                        result.provenance.get("input_sha256", ""),
                        channel["spin"],
                        *values,
                        "success",
                        len(result.warnings),
                    )
                )
            if not rows:
                raise ValueError("Missing spin channels")
        except Exception as exc:
            # File parsers raise different exceptions. Keep other inputs usable.
            yield (name, "", "", "", "", "", "unavailable-" + type(exc).__name__, "")
        else:
            yield from rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="Create a new CSV file (default stdout)")
    args = parser.parse_args(argv)
    if args.output and args.output.resolve() in {path.resolve() for path in args.files}:
        parser.error("Select an output file distinct from every input.")
    try:
        stream = args.output.open("x", newline="", encoding="utf-8") if args.output else sys.stdout
    except OSError as exc:
        parser.error(str(exc))
    failed = False
    try:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(COLUMNS)
        for row in compare(args.files):
            writer.writerow(row)
            failed |= row[-2] != "success"
    finally:
        if args.output:
            stream.close()
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
