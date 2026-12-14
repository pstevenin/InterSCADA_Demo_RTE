# tests/e2e/test_prepare_input.py
from demo import prepare_input as prep
from demo.config import config
from demo.utils import get_network_files
from lxml import etree
from pathlib import Path
from typing import Any, cast
import json
import pytest


def test_prepare_input_line_fault_creates_temp_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    End-to-end test of prepare_input() for a single line fault.

    This test:
      - builds a minimal fake .iidm/.dyd/.jobs/.par files.
      - creates a single line fault JSON.
      - patches get_line_params to avoid using a real pypowsybl network.
      - calls prepare_input().
      - checks that per-fault temp directory and modified files exist.

    :param tmp_path: temporary Path for test.
    :param monkeypatch: pytest fixture to temporary set attributes, functions, etc.
    :return:None.
    """

    # Configure paths to point to correct folder
    monkeypatch.setattr(config, "OUTPUT_TEMP_DIR", tmp_path / "output_temp", raising=False)
    monkeypatch.setattr(config, "OUTPUT_EEAC_DIR", tmp_path / "output_eeac", raising=False)
    monkeypatch.setattr(config, "OUTPUT_RESULTS_DIR", tmp_path / "output_results", raising=False)
    monkeypatch.setattr(config, "NETWORK_FILE_TYPE", "iidm", raising=False)

    # Fake folder with required files
    network_dir = tmp_path / "network"
    network_dir.mkdir()
    iidm_file = network_dir / "case.iidm"
    dyd_file = network_dir / "case.dyd"
    jobs_file = network_dir / "case.jobs"
    par_file = network_dir / "case.par"
    iidm_file.write_text("<root/>")

    # Minimal .dyd XML content
    dyd_root = etree.Element("root")
    dyd_tree = cast(Any, etree.ElementTree(dyd_root))
    dyd_tree.write(str(dyd_file), xml_declaration=True, encoding="utf-8")

    # Minimal .par XML content
    par_root = etree.Element("root")
    par_tree = cast(Any, etree.ElementTree(par_root))
    par_tree.write(str(par_file), xml_declaration=True, encoding="utf-8")

    jobs_file.write_text("<root/>")

    # Create a single line fault file
    faults_dir = tmp_path / "faults"
    faults_dir.mkdir()
    fault_path = faults_dir / "fault_line.json"
    fault_data = {
        "fault_type": "Line",
        "static_id": "LINE_1",
        "terminal_1": "BUS1",
        "terminal_2": "BUS2",
        "r_fault": 0.1,
        "x_fault": 0.2,
        "t_begin_fault": 1.0,
        "t_end_fault": 1.2,
        "t_disconnect": 1.3,
        "d_terminal_1": 0.5,
    }
    fault_path.write_text(json.dumps(fault_data))

    # Patch get_line_params to avoid pypowsybl usage
    def fake_get_line_params(_static_id: str, _iidm_file_arg: Path) -> tuple[float, float, float, float]:
        # Return arbitrary R, X, G, B values
        return 0.01, 0.02, 0.0, 0.0

    monkeypatch.setattr(prep, "get_line_params", fake_get_line_params)

    # Call prepare_input function
    prep.prepare_input(network_dir, [fault_path])

    # Check that temp fault directory and files exist
    fault_temp_dir = config.OUTPUT_TEMP_DIR / network_dir.name / fault_path.stem
    assert fault_temp_dir.is_dir()

    temp_iidm, temp_dyd, temp_jobs, temp_par = get_network_files(fault_temp_dir)
    assert temp_iidm.exists()
    assert temp_dyd.exists()
    assert temp_jobs.exists()
    assert temp_par.exists()

    # Check that .dyd and .par have been enriched by EEAC-specific content

    # For .dyd, we expect a LineFault blackBoxModel
    tree_dyd = etree.parse(str(temp_dyd))
    root_dyd = tree_dyd.getroot()
    line_fault_elems = root_dyd.xpath("//*[local-name()='blackBoxModel' and @id='LineFault']")
    assert line_fault_elems, "LineFault blackBoxModel should have been added"

    # For .par, we expect sets Fault and Disconnect
    tree_par = etree.parse(str(temp_par))
    root_par = tree_par.getroot()
    set_ids = {elem.get("id") for elem in root_par.findall(".//set")}
    assert "Fault" in set_ids
    assert "Disconnect" in set_ids
