"""Console logging shared by all BHoM Python toolkits."""

import logging
import sys

from .. import TOOLKIT_NAME

LOG_FORMAT = "%(name)s|%(levelname).1s|%(message)s (%(filename)s:%(lineno)d)"


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Get a console logger using the standard BHoM format.

    Downstream toolkits should use this rather than configuring their own handlers, so that log formatting
    is controlled in one place. Calling this repeatedly with the same name returns the same logger without
    adding duplicate handlers.

    Args:
        name: The logger name, typically the toolkit name (e.g. "LadybugTools_Toolkit").
        level: The initial logging level.

    Returns:
        The configured logger.
    """
    logger = logging.getLogger(f"{name}[console]")
    if not any(getattr(handler, "_bhom_console", False) for handler in logger.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt="%Y-%m-%d %H:%M:%S"))
        handler._bhom_console = True  # type: ignore[attr-defined]
        logger.addHandler(handler)
        logger.setLevel(level)
    logger.propagate = False
    return logger


CONSOLE_LOGGER = get_logger(TOOLKIT_NAME)
