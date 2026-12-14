# tests/unit/test_compute_cct.py
from demo import dynawo_runner
from lxml import etree
from pathlib import Path
import pytest


def test_compute_cct(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Checking dichotomy process:
    - t_fault = 1.0
    - LOW_BOUND = 0.0, HIGH_BOUND = 1.0, GAP = 0.1
    - choose a threshold at t_fault + 0.5 = 1.5 :
      * if m < 1.5 -> simulation OK (returncode=0)
      * if m >= 1.5 -> simulation KO (returncode=1)
    Checking CCT ≈ 0.469s and correct generator.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """

    # Files
    par_file = tmp_path / "test.par"
    jobs_file = tmp_path / "jobs.xml"
    par_file.write_text("")   # ignored by parse_xml
    jobs_file.write_text("")

    # Config used by dynawo_runner.compute_cct
    class DummyConfig:
        LOW_BOUND = 0.0
        HIGH_BOUND = 1.0
        GAP = 0.1
        DYNAWO_DIR = "/fake/dynawo"
        DYNAWO_EXE = "dynawo.sh"

    monkeypatch.setattr(dynawo_runner, "config", DummyConfig)

    # Set minimal XML function to file
    def fake_parse_xml(path: Path) -> tuple[etree, etree] | AssertionError:
        if path == par_file:
            # fault_tBegin = 1.0
            root = etree.Element("root")
            etree.SubElement(root, "par", name="fault_tBegin", value="1.0")
            tree = etree.ElementTree(root)
            return tree, root
        elif path == jobs_file:
            # outputs.dir and log file
            root = etree.Element("root")
            outputs = etree.SubElement(root, "outputs", directory="outdir")
            etree.SubElement(outputs, "appender", file="dynawo.log")
            tree = etree.ElementTree(root)
            return tree, root
        else:
            raise AssertionError(f"Unexpected parse_xml path: {path}")

    monkeypatch.setattr(dynawo_runner, "parse_xml", fake_parse_xml)

    # get last time value passed to update_par_file
    last_value: dict[str, float|None] = {"v": None}

    def fake_update_par_file(_file_path: Path, value: float) -> None:
        last_value["v"] = value

    monkeypatch.setattr(dynawo_runner, "update_par_file", fake_update_par_file)

    # extract_gen function: always returns same generator ID
    monkeypatch.setattr(dynawo_runner, "extract_gen", lambda path: "GEN_01")

    # subprocess.run: give success/fail function to last_value["v"]
    # "real" CCT threshold to 1.5
    def fake_run(*_args, **_kwargs):
        m = last_value["v"]
        class Res:
            pass
        res = Res()
        if m < 1.5:
            res.returncode = 0  # success
        else:
            res.returncode = 1  # fail
        return res

    monkeypatch.setattr(dynawo_runner.subprocess, "run", fake_run)

    # Call to compute_cct function
    cct, gen = dynawo_runner.compute_cct(par_file, jobs_file)

    # With LOW_BOUND=0, HIGH_BOUND=1, GAP=0.1, t_fault=1 and threshold=1.5,
    # dichotomy gives CCT ≈ 0.469s
    assert gen == "GEN_01"
    assert cct == pytest.approx(0.469, rel=1e-3)
