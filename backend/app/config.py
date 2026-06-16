from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_prefix="KUBERUNNER_",
        extra="ignore",
    )

    k8s_namespace: str = "default"
    k8s_kubeconfig: str = ""
    db_path: str = "./data/kuberunner.db"
    reports_dir: str = "./data/reports"
    max_concurrent: int = 5
    job_timeout_seconds: int = 600
    default_image: str = "test-runner:latest"

    image_map: dict[str, str] = {
        "api_test": "test-runner:latest",
        "unit_test": "test-runner:latest",
        "integration_test": "test-runner:latest",
    }

    def resolve_db_path(self) -> Path:
        path = Path(self.db_path)
        if not path.is_absolute():
            path = ROOT_DIR / path
        return path

    def resolve_reports_dir(self) -> Path:
        path = Path(self.reports_dir)
        if not path.is_absolute():
            path = ROOT_DIR / path
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
