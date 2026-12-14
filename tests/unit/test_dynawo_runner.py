# tests/unit/test_dynawo_runner.py
from demo import dynawo_runner
from demo.config import config
from pathlib import Path
import pytest
import xml.etree.ElementTree as ET


def test_run_dynawo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Checking run_dynawo function:
    - filter fault list to simulate.
    - aggregate results of _one_run_dynawo function in one dict.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """

    # Fake network_dir
    network_dir = tmp_path / "N1"
    network_dir.mkdir()

    # Fake faults files
    fault_dir = tmp_path / "faults"
    fault_dir.mkdir(parents=True, exist_ok=True)

    fault_files = [
        fault_dir / "F1.json",
        fault_dir / "F2.json",
        fault_dir / "F3.json",
    ]
    for f in fault_files:
        f.write_text("{}")

    def fake_get_fault_files() -> list[Path]:
        return fault_files

    # Mock of _one_run_dynawo: returns simple results
    def fake_one_run_dynawo(fault_file, *_args, **_kwargs) -> tuple[str, dict[str, str]] | AssertionError:
        if fault_file.stem == "F1":
            return "F1", {"status": "OK"}
        if fault_file.stem == "F3":
            return "F3", {"status": "NOK"}
        # No call for F2
        raise AssertionError(f"Unexpected fault {fault_file.stem}")

    monkeypatch.setattr(dynawo_runner, "get_fault_files", fake_get_fault_files)
    monkeypatch.setattr(dynawo_runner, "_one_run_dynawo", fake_one_run_dynawo)
    monkeypatch.setattr(config, "CPU", 2, raising=False)

    # F1 and F3 only in faults_list2
    faults_list2 = ["F1", "F3"]

    result = dynawo_runner.run_dynawo(network_dir, faults_list2)
    assert result == {
        "F1": {"status": "OK"},
        "F3": {"status": "NOK"},
    }


def test_update_par_file(tmp_path: Path) -> None:
    """
    Checking update_par_file function: updates fault_tEnd, line_tEnd and event_tEvent in .par file.

    :param tmp_path: temporary Path for test.
    :return: None.
    """

    par_file = tmp_path / "test.par"
    root = ET.Element("root")

    ET.SubElement(root, "par", {"name": "fault_tEnd", "value": "1.0"})
    ET.SubElement(root, "par", {"name": "line_tEnd", "value": "1.0"})
    ET.SubElement(root, "par", {"name": "event_tEvent", "value": "1.0"})

    tree = ET.ElementTree(root)
    tree.write(par_file, encoding="UTF-8", xml_declaration=True)

    # Call
    from demo.dynawo_runner import update_par_file

    update_par_file(par_file, 2.5)

    # Reread
    tree = ET.parse(par_file)
    root = tree.getroot()
    values = {elem.get("name"): elem.get("value") for elem in root.findall(".//par")}
    assert values["fault_tEnd"] == "2.5"
    assert values["line_tEnd"] == "2.5"
    assert values["event_tEvent"] == "2.5"


def test_extract_gen_generator(tmp_path: Path) -> None:
    """
    Checking parsing log in extract_gen function: parsing generator name

    :param tmp_path: temporary Path for test.
    :return: None.
    """

    log_file = tmp_path / "dynawo.log"
    log_file.write_text(
        "INFO | something...\n"
        "2024-01-01 00:00:00 | ERROR | GEN_01 : Voltage angle diverged\n"
        "INFO | end\n"
    )

    from demo.dynawo_runner import extract_gen
    gen = extract_gen(log_file)
    assert gen == "GEN_01"


def test_extract_gen_no_generator(tmp_path: Path) -> None:
    """
    Checking parsing log in extract_gen function: parsing None if no generator.

    :param tmp_path: temporary Path for test.
    :return: None.
    """

    log_file = tmp_path / "dynawo.log"
    log_file.write_text("INFO | no error here\n")

    from demo.dynawo_runner import extract_gen
    gen = extract_gen(log_file)
    assert gen is None


def test_find_name(tmp_path: Path) -> None:
    """
    Checking generator name in find_name function.

    :param tmp_path: temporary Path for test.
    :return: None.
    """

    xml_file = tmp_path / "network.iidm"
    xml_file.write_text(
        "<root>"
        "  <generator id='GEN_01' name='Gen A'/>"
        "  <generator id='GEN_02' name='Gen B'/>"
        "</root>"
    )

    from demo.dynawo_runner import find_name
    name = find_name("GEN_01", xml_file)
    assert name == "Gen A"

    name_none = find_name("GEN_UNKNOWN", xml_file)
    assert name_none is None
