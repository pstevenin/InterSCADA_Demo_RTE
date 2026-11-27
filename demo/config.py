import argparse
import json
from pathlib import Path
import os
import sys

BASE_DIR = Path(__file__).resolve().parent
DEMO_DIR = BASE_DIR.parent
DEFAULT_CONFIG = BASE_DIR / "param_example.json"


def parse_config(argv=None):
    parser = argparse.ArgumentParser(
        prog="demo", description="Choose configuration file."
    )
    parser.add_argument(
        "-c",
        "--config",
        default=None,
        help="configuration json file name (default: param_example.json)",
    )
    return parser.parse_args(argv)


class Config:
    """Empty when created, filled by load()."""

    def load(self, config_path=None):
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

        print(f"[DEBUG] BASE_DIR: {BASE_DIR}")
        print(f"[DEBUG] DEMO_DIR: {DEMO_DIR}")
        print(f"[DEBUG] Config path: {path}")
        print(f"[DEBUG] GEN_MODELS path: {self.GEN_MODELS}")
        print(f"[DEBUG] GEN_MODELS path: {self.DYNAWO_DIR}")
        print(f"[DEBUG] DYNAWO_HOME: {os.environ.get('DYNAWO_HOME')}")
        print(f"[DEBUG] LD_LIBRARY_PATH: {os.environ.get('LD_LIBRARY_PATH')}")
        print(f"[DEBUG] Python executable: {sys.executable}")
        print(f"[DEBUG] VIRTUAL_ENV: {os.environ.get('VIRTUAL_ENV')}")
        print(f"[DEBUG] PATH: {os.environ.get('PATH')}")

        return self


config = Config()


def init_config(argv=None):
    """to call once, at start of demo()."""
    return config.load(parse_config(argv).config)