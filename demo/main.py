import json
import logging
import os
import shutil
import sys
import time
from datetime import datetime, timedelta
from demo.config import config, init_config
from demo.eeac_runner import parse_eeac_results, run_eeac
from demo.dynawo_runner import run_dynawo
from demo.utils import get_fault_files
from demo.prepare_input import prepare_input
from pathlib import Path

# Set default config.yml file for Dynawo
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "data"
os.environ["GRAALVM_OPTIONS"] = f"-Dpowsybl.config.dirs={CONFIG_DIR}"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def demo(args=None) -> None:
    """
    Main program: run demo process every x minutes.
    """

    skip_eeac = init_config(args)

    # Delete previous outputs
    if os.path.isdir(config.OUTPUT_DIR):
        shutil.rmtree(config.OUTPUT_DIR)

    # Network folder list
    network_dirs = []
    for d in config.NETWORK_DIR.iterdir():
        network_dirs.append(d)
    network_dirs.sort()

    now = datetime.now()
    logger.info("Starting new processing cycle")

    # Process demo for each network, every x minutes.
    for network_dir in network_dirs:
        process_network(network_dir, skip_eeac)
        if network_dir != network_dirs[-1]:
            # Wait before next run
            next_run = now + timedelta(minutes=config.TIME_LAP)
            logger.info(f"Next run scheduled at {next_run}")
            time.sleep(config.TIME_LAP * 60)


def process_network(network_dir: Path, skip_eeac: bool) -> None:
    """
    Process EEAC + dynawo-algorithms.

    :param network_dir: network files folder.
    :param skip_eeac: if True, skip EEAC and launch Dynawo on all faults.
    :return: None.
    """

    network_name = network_dir.name
    logger.info(f"Processing network: {network_name}")

    # Step 1: Prepare Inputs
    fault_files = get_fault_files()
    prepare_input(network_dir, fault_files)

    result_eeac = {}
    result_dynawo = {}

    if not skip_eeac:

        # Step 2: Run EEAC algorithm
        run_eeac(network_dir)

        # Step 3: Parse EEAC results
        list1, list2 = parse_eeac_results(network_dir)

        # Save list 1 results
        if list1:
            for fault_name, cct, cluster in list1:
                result_eeac[fault_name] = {
                    "status": "OK",
                    "margin": "None",
                    "CCT": cct,
                    "critical_generator": cluster,
                }

        # Step 4: Run dynawo for list 2
        if list2:
            result_dynawo = run_dynawo(network_dir, list2)

    else:
        # EEAC not run: Dynawo must be run on all faults
        all_faults = [f.stem for f in fault_files]
        result_dynawo = run_dynawo(network_dir, all_faults)

    # Step 5: Write final results
    output_result_dir = config.OUTPUT_RESULTS_DIR / network_name
    output_result_dir.mkdir(parents=True, exist_ok=True)
    result_final = {**result_eeac, **result_dynawo}
    (output_result_dir / "result.json").write_text(json.dumps(result_final, indent=2))

if __name__ == "__main__":
    demo(sys.argv[1:])