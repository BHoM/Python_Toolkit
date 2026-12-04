"""File logging for the Python_Toolkit (written lazily, only when something is logged)."""

import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler

from .. import BHOM_LOG_FOLDER, TOOLKIT_NAME

formatter = logging.Formatter("%(message)s")
handler = RotatingFileHandler(
    str(BHOM_LOG_FOLDER / f"{TOOLKIT_NAME}_{datetime.now().strftime('%Y%m%d')}.log"),
    mode="a",
    maxBytes=25 * 1024 * 1024,  # 25mb max before file overwritten
    backupCount=1,
    encoding="utf-8",
    delay=True,  # do not create the file until something is logged
)
handler.setLevel(logging.DEBUG)
handler.setFormatter(formatter)

ANALYTICS_LOGGER = logging.getLogger(f"{TOOLKIT_NAME}")
ANALYTICS_LOGGER.propagate = False
ANALYTICS_LOGGER.setLevel(logging.DEBUG)
ANALYTICS_LOGGER.addHandler(handler)
