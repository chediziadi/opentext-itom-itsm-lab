
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_NAME = os.getenv(
        "APP_NAME",
        "OpenText ITOM-ITSM Integration Lab"
    )

    APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    SIMULATION_MODE = os.getenv(
        "SIMULATION_MODE", "true"
    ).lower() == "true"

    MAX_PROCESSING_ATTEMPTS = int(
        os.getenv("MAX_PROCESSING_ATTEMPTS", "3")
    )

    CORRELATION_WINDOW_MINUTES = int(
        os.getenv("CORRELATION_WINDOW_MINUTES", "30")
    )

    STALE_EVENT_TIMEOUT_MINUTES = int(
        os.getenv("STALE_EVENT_TIMEOUT_MINUTES", "10")
    )

    RECOVERY_SCHEDULER_INTERVAL_SECONDS = int(
        os.getenv("RECOVERY_SCHEDULER_INTERVAL_SECONDS", "60")
    )

    SUPPORTED_SOURCES = {"OPSBRIDGE", "NNMI"}

    API_KEY = os.getenv("API_KEY", "")
    MONITORING_API_KEY = os.getenv("MONITORING_API_KEY", "")

    SMAX_API_URL = os.getenv(
        "SMAX_API_URL",
        "http://127.0.0.1:8000/smax"
    )

    MAX_SMAX_SYNC_ATTEMPTS = int(
        os.getenv("MAX_SMAX_SYNC_ATTEMPTS", "5")
    )


settings = Settings()
