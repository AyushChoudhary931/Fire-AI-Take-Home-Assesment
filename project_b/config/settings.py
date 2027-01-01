
from pathlib import Path

import yaml


ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT_DIR / "project_b" / "config" / "settings.yaml"


def load_settings() -> dict:
    """Load project configuration from YAML."""

    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


if __name__ == "__main__":
    settings = load_settings()
    print(settings["project"]["name"])
    print("Configuration loaded successfully.")
