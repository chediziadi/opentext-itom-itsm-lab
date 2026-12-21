
import logging
import os


def configure_logging():
    log_level = os.getenv(
        "LOG_LEVEL",
        "INFO"
    ).upper()

    numeric_level = getattr(
        logging,
        log_level,
        logging.INFO
    )

    logging.basicConfig(
        level=numeric_level,
        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True
    )


def get_logger(name: str):
    return logging.getLogger(name)
