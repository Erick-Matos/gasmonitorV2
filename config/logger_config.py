import logging
import sys


def setup_logging() -> logging.Logger:
    """Configura o logger para o projeto GasMonitor."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    logger = logging.getLogger("GasMonitor")
    logger.setLevel(logging.INFO)
    return logger
