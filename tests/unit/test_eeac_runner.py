# tests/unit/test_eeac_runner.py
from demo import eeac_runner
from demo.config import config
from pathlib import Path
import json
import pytest


def test_run_eeac(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Checking run_eeac function:
    - get faut list via get_fault_files function.
    - run _one_run_eeac for each fault.
    - respect parallelism.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """

    # Prepare fake "network_dir"
    network_dir = tmp_path / "N1"
    network_dir.mkdir()

    # Force EEAC output folder
    monkeypatch.setattr(config, "OUTPUT_EEAC_DIR", tmp_path / "eeac_output", raising=False)
    monkeypatch.setattr(config, "CPU", 2, raising=False)

    # Simulate fault files list
    fault_dir = tmp_path / "faults"
    fault_dir.mkdir(parents=True, exist_ok=True)

    fault_files = [
        fault_dir / "f1.json",
        fault_dir / "f2.json"
    ]

    for f in fault_files:
        f.write_text("{}")

    def fake_get_fault_files() -> list:
        return fault_files

    # Capture calls to _one_run_eeac
    called_faults = []

    def fake_one_run_eeac(fault_file, *_args, **_kwargs) -> None:
        called_faults.append(fault_file)

    monkeypatch.setattr(eeac_runner, "get_fault_files", fake_get_fault_files)
    monkeypatch.setattr(eeac_runner, "_one_run_eeac", fake_one_run_eeac)

    # Call
    eeac_runner.run_eeac(network_dir)

    # Verify each fault file is treated
    assert {f for f in called_faults} == set(fault_files)


def test_parse_eeac(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Checking parse_eeac_results function logic regarding faults classification.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return: None.
    """

    # Force OUTPUT_EEAC_DIR and some parameters
    monkeypatch.setattr(config, "OUTPUT_EEAC_DIR", tmp_path / "eeac_output", raising=False)
    monkeypatch.setattr(config, "OUTPUT_EEAC_FILE", "eeac_results.json", raising=False)
    monkeypatch.setattr(config, "PROTECTION_DELAY", 0.1, raising=False)
    monkeypatch.setattr(config, "DELTA", 0.1, raising=False)

    # Network folder
    network_dir = tmp_path / "N1"
    network_dir.mkdir()
    network_name = network_dir.name

    temp_output_dir = config.OUTPUT_EEAC_DIR / network_name
    temp_output_dir.mkdir(parents=True, exist_ok=True)

    # Fault1 : ALWAYS STABLE
    f1_dir = temp_output_dir / "fault1"
    f1_dir.mkdir()
    (f1_dir / config.OUTPUT_EEAC_FILE).write_text(json.dumps({
        "fault1": {
            "status": "ALWAYS STABLE",
            "CCT": 0.4,
            "critical_cluster": "CL1",
        }
    }))

    # Fault2 : POTENTIALLY STABLE with margin
    # cct/2 = 0.3 >= PROTECTION_DELAY+DELTA = 0.2 → stable
    f2_dir = temp_output_dir / "fault2"
    f2_dir.mkdir()
    (f2_dir / config.OUTPUT_EEAC_FILE).write_text(json.dumps({
        "fault2": {
            "status": "POTENTIALLY STABLE",
            "CCT": 0.6,
            "critical_cluster": "CL2",
        }
    }))

    # Fault3 : POTENTIALLY STABLE with no margin → unstable
    # cct/2 = 0.1 < 0.2
    f3_dir = temp_output_dir / "fault3"
    f3_dir.mkdir()
    (f3_dir / config.OUTPUT_EEAC_FILE).write_text(json.dumps({
        "fault3": {
            "status": "POTENTIALLY STABLE",
            "CCT": 0.2,
            "critical_cluster": "CL3",
        }
    }))

    # Fault4 : empty file → unstable
    f4_dir = temp_output_dir / "fault4"
    f4_dir.mkdir()
    (f4_dir / config.OUTPUT_EEAC_FILE).write_text(json.dumps({}))

    l_stable, l_unstable = eeac_runner.parse_eeac_results(network_dir)

    # l_stable get (fault_name, cct, cluster)
    stable_faults = {name for (name, cct, cl) in l_stable}
    assert stable_faults == {"fault1", "fault2"}

    # l_unstable get unstable faults names
    assert set(l_unstable) == {"fault3", "fault4"}