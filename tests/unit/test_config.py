# tests/unit/test_config.py
from pathlib import Path
import demo.config as config_mod
import json
import pytest


def make_sample_config_json(tmp_path: Path) -> Path:
    """
    Create minimal param_example.json for tests.

    :param tmp_path: temporary Path for test.
    :return cfg_path: Path containing JSON config file.
    """

    data = {
        "paths": {
            "dynawo": "dynawo-rte",
            "input": "input",
            "faults": "faults",
            "network": "network",
            "output": "output",
            "output_temp": "output_temp",
            "output_eeac": "output_eeac",
            "output_results": "output_results",
        },
        "filenames": {
            "eeac_clusters_results": "eeac_results.json",
            "eeac_param": "eeac_param.json",
            "dynawo_exe": "dynawo.sh",
            "network_file_type": "iidm",
        },
        "parameters": {
            "protection_delay": 0.1,
            "delta": 0.01,
            "base_power": 100.0,
            "time_lap": 30,
            "low_bound": 0.0,
            "high_bound": 1.0,
            "gap": 0.05,
            "cpu": 4,
        },
        "specific": {
            "gen_models": "data/genmodels.csv",
        },
    }
    cfg_path = tmp_path / "param_example.json"
    cfg_path.write_text(json.dumps(data))
    return cfg_path


def test_load(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Checking load function:
    - reads JSON file correctly.
    - get correct Paths.
    - fill attributes to Config Class.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """

    # Create BASE_DIR environment + JSON file
    cfg_file = make_sample_config_json(tmp_path)

    # Patch BASE_DIR, DEMO_DIR and DEFAULT_CONFIG in the demo.config module
    monkeypatch.setattr(config_mod, "BASE_DIR", tmp_path)
    monkeypatch.setattr(config_mod, "DEMO_DIR", tmp_path)
    monkeypatch.setattr(config_mod, "DEFAULT_CONFIG", cfg_file)
    cfg = config_mod.Config().load()

    # Resolve Paths
    assert cfg.DYNAWO_DIR == (tmp_path / "dynawo-rte").resolve()
    assert cfg.INPUT_DIR == (tmp_path / "input").resolve()
    assert cfg.FAULTS_DIR == (tmp_path / "faults").resolve()
    assert cfg.OUTPUT_RESULTS_DIR == (tmp_path / "output_results").resolve()

    # Parameters
    assert cfg.TIME_LAP == 30
    assert cfg.CPU == 4
    assert cfg.PROTECTION_DELAY == 0.1

    # Optional field
    assert cfg.GEN_MODELS == (tmp_path / "data/genmodels.csv").resolve()


def test_load_missing_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Checking load function: raises FileNotFoundError when config file does not exist.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """

    # Force BASE_DIR and DEFAULT_CONFIG to non-existent path
    monkeypatch.setattr(config_mod, "BASE_DIR", tmp_path)
    monkeypatch.setattr(config_mod, "DEFAULT_CONFIG", tmp_path / "missing.json")

    with pytest.raises(FileNotFoundError):
        config_mod.Config().load()
