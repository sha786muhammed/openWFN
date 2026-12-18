import csv

import pytest

from openwfn.compare import compare, main
from openwfn.examples import install_examples


def test_restricted_and_triplet(tmp_path):
    (water,) = install_examples(tmp_path)
    oxygen = tmp_path / "everyday-qc" / "oxygen_triplet.molden"
    rows = list(compare([water, oxygen]))
    assert [row[2] for row in rows] == ["restricted", "alpha", "beta"]
    assert [row[5] for row in rows] == pytest.approx([20.090801, 26.651499, 18.737859])
    assert all(len(row[1]) == 64 for row in rows)


def test_partial_failure_and_exclusive_output(tmp_path):
    (water,) = install_examples(tmp_path)
    out = tmp_path / "results.csv"
    bad = tmp_path / "=missing.fchk"
    assert main([str(bad), str(water), "-o", str(out)]) == 1
    with out.open(encoding="utf-8", newline="") as stream:
        error, ok = csv.DictReader(stream)
    assert error["input"] == "'=missing.fchk"
    assert error["status"] == "missing-or-not-file"
    assert ok["status"] == "success"
    assert str(tmp_path) not in out.read_text()
    original = out.read_bytes()
    with pytest.raises(SystemExit):
        main([str(water), "-o", str(out)])
    assert out.read_bytes() == original


def test_empty_and_alias(tmp_path):
    empty = tmp_path / "empty.molden"
    empty.touch()
    assert next(compare([empty]))[-2] == "empty-file"
    missing = tmp_path / "future.fchk"
    with pytest.raises(SystemExit):
        main([str(missing), "-o", str(missing)])
    assert not missing.exists()
