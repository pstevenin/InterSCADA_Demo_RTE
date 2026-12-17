from argparse import Namespace
from pathlib import Path
import argparse
import json

BASE_DIR = Path(__file__).resolve().parent
DEMO_DIR = BASE_DIR.parent
DEFAULT_CONFIG = BASE_DIR / "param_example.json"


def parse_config(argv=None) -> Namespace:
    """
    Parse configuration options.
    """

    parser = argparse.ArgumentParser(
        prog="demo", description="Choose configuration file."
    )
    parser.add_argument(
        "-c",
        "--config",
        default=None,
        help="configuration json file name (default: param_example.json)",
    )
    parser.add_argument(
        "-s",
        "--skip-eeac",
        action="store_true",
        help="skip EEAC algorithm if set",
    )
    return parser.parse_args(argv)


class Config:
    DYNAWO_DIR: Path
    INPUT_DIR: Path
    FAULTS_DIR: Path
    NETWORK_DIR: Path
    OUTPUT_DIR: Path
    OUTPUT_TEMP_DIR: Path
    OUTPUT_EEAC_DIR: Path
    OUTPUT_RESULTS_DIR: Path

    OUTPUT_EEAC_FILE: str
    EEAC_PARAM_FILE: str
    DYNAWO_EXE: str
    NETWORK_FILE_TYPE: str

    PROTECTION_DELAY: float
    DELTA: float
    BASE_POWER: float
    TIME_LAP: float
    LOW_BOUND: float
    HIGH_BOUND: float
    GAP: float
    CPU: int

    GEN_MODELS: Path | None

    def load(self, config_path=None):
        """
        Loading configuration parameters.

        :param config_path:
        :return: None.
        """

        path = (BASE_DIR / config_path).resolve() if config_path else DEFAULT_CONFIG
        if not path.exists():
            raise FileNotFoundError(f"No such file or directory: '{path}'")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        paths = data["paths"]
        filenames = data["filenames"]
        params = data["parameters"]
        specific = data.get("specific", {})

        # Paths
        self.DYNAWO_DIR = (BASE_DIR / paths["dynawo"]).resolve()
        self.INPUT_DIR = (BASE_DIR / paths["input"]).resolve()
        self.FAULTS_DIR = (BASE_DIR / paths["faults"]).resolve()
        self.NETWORK_DIR = (BASE_DIR / paths["network"]).resolve()
        self.OUTPUT_DIR = (BASE_DIR / paths["output"]).resolve()
        self.OUTPUT_TEMP_DIR = (BASE_DIR / paths["output_temp"]).resolve()
        self.OUTPUT_EEAC_DIR = (BASE_DIR / paths["output_eeac"]).resolve()
        self.OUTPUT_RESULTS_DIR = (BASE_DIR / paths["output_results"]).resolve()

        # Filenames
        self.OUTPUT_EEAC_FILE = filenames["eeac_clusters_results"]
        self.EEAC_PARAM_FILE = filenames["eeac_param"]
        self.DYNAWO_EXE = filenames["dynawo_exe"]
        self.NETWORK_FILE_TYPE = filenames["network_file_type"]

        # Parameters
        self.PROTECTION_DELAY = params["protection_delay"]
        self.DELTA = params["delta"]
        self.BASE_POWER = params["base_power"]
        self.TIME_LAP = params["time_lap"]
        self.LOW_BOUND = params["low_bound"]
        self.HIGH_BOUND = params["high_bound"]
        self.GAP = params["gap"]
        self.CPU = params["cpu"]

        # RTE specific (optional)
        gen_models_path = specific.get("gen_models")
        self.GEN_MODELS = (DEMO_DIR / gen_models_path).resolve() if gen_models_path is not None else None

        return self


config = Config()


def init_config(argv=None):
    """
    to call once, at start of demo().
    Returns the run_deeac flag from command line.
    """

    args = parse_config(argv)
    config.load(args.config)
    return args.skip_eeac