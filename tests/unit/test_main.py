# tests/unit/test_main.py
from demo import main
from demo.config import config
from pathlib import Path
import json
import pytest


def test_process_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Checking process_network function logic without launching EEAC or Dynawo:
    - run steps in correct order.
    - get correct results using EEAC or Dynawo.
    - write result.json with correct structure at the right place.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """
    # Prepare "network_dir"
    network_dir = tmp_path / "N1"
    network_dir.mkdir()

    # Patch output folders in config
    monkeypatch.setattr(config, "OUTPUT_RESULTS_DIR", tmp_path / "results", raising=False)

    # Mock functions called by process_network function

    def fake_get_fault_files() -> list[Path]:
        return [tmp_path / "faults" / "fault1.json"]

    def fake_prepare_input(network_dir_arg: Path, fault_files: list) -> None:
        # just check it's called
        assert network_dir_arg == network_dir
        assert fault_files == fake_get_fault_files()

    def fake_run_eeac(network_dir_arg: Path) -> None:
        assert network_dir_arg == network_dir

    def fake_parse_eeac_results(network_dir_arg: Path) -> tuple[list, list]:
        assert network_dir_arg == network_dir
        # list1 : fault OK
        # list2 : fault which goes through dynawo
        list1 = [("fault1", 0.1, "GEN1")]
        list2 = [("fault2", 0.2, "GEN2")]
        return list1, list2

    def fake_run_dynawo(network_dir_arg: Path, list2: list) -> dict:
        assert network_dir_arg == network_dir
        assert list2 == [("fault2", 0.2, "GEN2")]
        return {
            "fault2": {
                "status": "NOK",
                "margin": "0.05",
                "CCT": 0.2,
                "critical_generator": "GEN2",
            }
        }

    # Patches set on main module
    monkeypatch.setattr(main, "get_fault_files", fake_get_fault_files)
    monkeypatch.setattr(main, "prepare_input", fake_prepare_input)
    monkeypatch.setattr(main, "run_eeac", fake_run_eeac)
    monkeypatch.setattr(main, "parse_eeac_results", fake_parse_eeac_results)
    monkeypatch.setattr(main, "run_dynawo", fake_run_dynawo)

    # Call test function
    main.process_network(network_dir)

    # Verifier result JSON
    result_file = config.OUTPUT_RESULTS_DIR / "N1" / "result.json"
    assert result_file.exists()

    data = json.loads(result_file.read_text())
    assert "fault1" in data
    assert data["fault1"]["status"] == "OK"
    assert data["fault1"]["CCT"] == 0.1
    assert data["fault1"]["critical_generator"] == "GEN1"

    assert "fault2" in data
    assert data["fault2"]["status"] == "NOK"
    assert data["fault2"]["CCT"] == 0.2
    assert data["fault2"]["critical_generator"] == "GEN2"
