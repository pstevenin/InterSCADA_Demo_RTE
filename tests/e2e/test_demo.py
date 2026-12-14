# tests/e2e/test_demo.py
from demo import main
from demo import utils
from pathlib import Path
import json
import pytest


def test_demo_end_to_end_single_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    end-to-end test of the demo() function with mocked backends.

    This test exercises:
      - init_config()
      - deletion/creation of output directories
      - iteration over networks in NETWORK_DIR
      - process_network()
      - writing of final result.json

    External tools (EEAC, Dynawo, pypowsybl) are mocked out so the test
    does not depend on a real installation.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """

    # Build a fake project layout
    project_root = tmp_path
    networks_root = project_root / "networks"
    networks_root.mkdir()
    network_dir = networks_root / "N1"
    network_dir.mkdir()

    # Fake config object injected into demo.main and demo.utils
    class DummyConfig:
        def __init__(self, base: Path):
            self.NETWORK_DIR = networks_root
            self.FAULTS_DIR = base / "faults"
            self.FAULTS_DIR.mkdir()
            # Create one fault file so get_fault_files() has something to return
            (self.FAULTS_DIR / "fault1.json").write_text(json.dumps({
                "static_id": "FAULT1",
                "fault_type": "Line",
            }))
            self.OUTPUT_DIR = base / "output"
            self.OUTPUT_TEMP_DIR = base / "output_temp"
            self.OUTPUT_EEAC_DIR = base / "output_eeac"
            self.OUTPUT_RESULTS_DIR = base / "output_results"
            self.TIME_LAP = 0   # no real wait between networks
            self.CPU = 2

    dummy_config = DummyConfig(project_root)

    # Inject dummy config into main and utils (both modules have their own reference)
    monkeypatch.setattr(main, "config", dummy_config)
    monkeypatch.setattr(utils, "config", dummy_config)
    # Replace init_config with a no-op that returns our dummy config
    monkeypatch.setattr(main, "init_config", lambda args=None: dummy_config)

    # Mock the heavy functions used by process_network function
    def fake_prepare_input(network_dir_arg: Path, *_args) -> None:
        # Just ensure temp output directories exist for the single fault
        (dummy_config.OUTPUT_TEMP_DIR / network_dir_arg.name / "fault1").mkdir(
            parents=True, exist_ok=True
        )

    def fake_run_eeac(*_args) -> None:
        # Do nothing; EEAC results are provided by fake_parse_eeac_results
        pass

    def fake_parse_eeac_results(*_args) -> tuple[list, list]:
        # One fault is directly "stable", one goes to Dynawo
        list1 = [("fault1", 0.1, "GEN1")]
        list2 = [("fault2", 0.2, "GEN2")]
        return list1, list2

    def fake_run_dynawo(_network_dir_arg: Path, list2: list) -> dict:
        # Return synthetic Dynawo result
        assert list2 == [("fault2", 0.2, "GEN2")]
        return {
            "fault2": {
                "status": "NOK",
                "margin": "0.05",
                "CCT": 0.2,
                "critical_generator": "GEN2",
            }
        }

    monkeypatch.setattr(main, "prepare_input", fake_prepare_input)
    monkeypatch.setattr(main, "run_eeac", fake_run_eeac)
    monkeypatch.setattr(main, "parse_eeac_results", fake_parse_eeac_results)
    monkeypatch.setattr(main, "run_dynawo", fake_run_dynawo)

    # Avoid real sleeping in demo()
    monkeypatch.setattr(main.time, "sleep", lambda seconds: None)

    # Call demo() end-to-end
    main.demo([])

    # Check that result.json was written correctly
    result_file = dummy_config.OUTPUT_RESULTS_DIR / "N1" / "result.json"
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
