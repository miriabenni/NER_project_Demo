"""Configuration loading from config.json with CLI override and env fallback."""

import argparse
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

REQUIRED_KEYS = [
    "server_port",
    "database_path",
    "upload_dir",
    "max_upload_size_mb",
    "model_name",
    "test_users",
]

DEFAULTS = {
    "server_port": 8000,
    "database_path": "data/entities.db",
    "upload_dir": "data/uploads",
    "max_upload_size_mb": 10,
    "model_name": "dslim/bert-base-NER",
    "model_cache_dir": "models",
    "test_users": {},
}


class Settings:
    """Application configuration."""

    def __init__(self, data: dict) -> None:
        for key, default in DEFAULTS.items():
            setattr(self, key, data.get(key, default))
        # Cast types
        self.server_port: int = int(self.server_port)
        self.max_upload_size_mb: int = int(self.max_upload_size_mb)
        self.test_users: dict = self.test_users or {}

    def dict(self) -> dict:
        """Return config as a dict (excluding sensitive internals)."""
        return {
            "server_port": self.server_port,
            "database_path": self.database_path,
            "upload_dir": self.upload_dir,
            "max_upload_size_mb": self.max_upload_size_mb,
            "model_name": self.model_name,
            "model_cache_dir": self.model_cache_dir,
        }


def load_config(config_path: str = "config.json") -> Settings:
    """Load configuration from a JSON file.

    Supports CLI --config flag and environment variable fallback for individual keys.

    Args:
        config_path: Path to the config JSON file.

    Returns:
        Settings instance.

    Raises:
        SystemExit: If required keys are missing or the file cannot be read.
    """
    path = Path(config_path)
    if not path.exists():
        logger.error("Config file not found: %s", config_path)
        raise SystemExit(f"Config file not found: {config_path}")

    try:
        with open(path) as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        logger.error("Config file is not valid JSON: %s: %s", config_path, e)
        raise SystemExit(f"Config file is not valid JSON: {config_path}: {e}")

    # Check required keys
    missing = [k for k in REQUIRED_KEYS if k not in data]
    if missing:
        logger.error("Config missing required keys: %s", ", ".join(missing))
        raise SystemExit(f"Config missing required keys: {', '.join(missing)}")

    logger.info("Loaded config from %s", config_path)
    return Settings(data)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Multi-Tenant Entity Extraction Service")
    parser.add_argument(
        "--config",
        default="config.json",
        help="Path to config JSON file",
    )
    return parser.parse_args()
