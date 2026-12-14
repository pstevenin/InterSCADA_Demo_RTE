# tests/unit/test_utils.py
from demo import utils
from demo.config import config
from pathlib import Path
import pytest


def test_get_fault_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Checking get_fault_files function get all JSON files from the folder.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """

    faults_dir = tmp_path / "faults"
    faults_dir.mkdir()
    (faults_dir / "f1.json").write_text("{}")
    (faults_dir / "f2.json").write_text("{}")
    (faults_dir / "not_a_fault.txt").write_text("ignored")

    monkeypatch.setattr(config, "FAULTS_DIR", faults_dir, raising=False)

    files = utils.get_fault_files()
    names = {f.name for f in files}
    assert names == {"f1.json", "f2.json"}


def test_get_network_files(tmp_path):
    """
    Checking get_network_files function find all 4 files (.iidm, .dyd, .jobs, .par) from a folder.

    :param tmp_path: temporary Path for test.
    :return: None.
    """

    net_dir = tmp_path / "N1"
    net_dir.mkdir()
    (net_dir / "case.iidm").write_text("<root/>")
    (net_dir / "case.dyd").write_text("<root/>")
    (net_dir / "case.jobs").write_text("<root/>")
    (net_dir / "case.par").write_text("dummy")

    iidm, dyd, jobs, par = utils.get_network_files(net_dir)

    assert iidm.name.endswith(".iidm")
    assert dyd.name.endswith(".dyd")
    assert jobs.name.endswith(".jobs")
    assert par.name.endswith(".par")


def test_get_network_files_missing_file(tmp_path):
    """
    Checking get_network_files function gets FileNotFoundError on missing file.

    :param tmp_path: temporary Path for test.
    :return: None.
    """

    net_dir = tmp_path / "N1"
    net_dir.mkdir()
    (net_dir / "case.iidm").write_text("<root/>")

    with pytest.raises(FileNotFoundError):
        utils.get_network_files(net_dir)


def test_parse_xml(tmp_path):
    """
    Checking parse_xml function:
    - parse correctly xml file.
    - returns existing (tree, root) couple.

    :param tmp_path: temporary Path for test.
    :return: None.
    """

    xml_file = tmp_path / "test.xml"
    xml_file.write_text("<root><child>value</child></root>")

    tree, root = utils.parse_xml(xml_file)
    assert root.tag == "root"
    assert root[0].tag == "child"
    assert root[0].text == "value"
