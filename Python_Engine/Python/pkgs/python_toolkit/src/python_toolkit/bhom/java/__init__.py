"""Java provisioning utilities shared by all BHoM Python toolkits."""

import platform
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from .. import BHOM_VERSION, TOOLKIT_NAME
from ..logging import CONSOLE_LOGGER


def _download(url: str, destination: Path) -> None:
    """Stream a download to a temporary file, then move it into place."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    CONSOLE_LOGGER.info("Downloading %s to %s. This may take some time.", url, destination.name)

    request = urllib.request.Request(url, headers={"User-Agent": f"BHoM/{BHOM_VERSION} ({TOOLKIT_NAME})"})
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as output:
            temporary_path = Path(output.name)
            with urllib.request.urlopen(request, timeout=120) as response:
                shutil.copyfileobj(response, output, length=1024 * 1024)

        if temporary_path.stat().st_size == 0:
            raise OSError(f"Downloaded an empty file: {url}")

        temporary_path.replace(destination)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def get_java_exe() -> Path:
    """Return path to a user-local Java executable."""
    if platform.system() != "Windows":
        raise OSError("This provisioning implementation supports Windows only.")

    architecture = {
        "amd64": "x64",
        "x86_64": "x64",
        "arm64": "aarch64",
        "aarch64": "aarch64",
    }.get(platform.machine().lower())

    if architecture is None:
        raise OSError(f"Unsupported architecture: {platform.machine()}")

    jdk_directory = Path.home() / ".java"
    jdk_directory.mkdir(parents=True, exist_ok=True)
    java_candidates = sorted(jdk_directory.glob("**/java.exe"))

    if not java_candidates:
        archive = Path.home() / "Downloads" / f"jdk-21-{architecture}.zip"
        url = f"https://api.adoptium.net/v3/binary/latest/21/ga/windows/{architecture}/jdk/hotspot/normal/eclipse"

        if not archive.exists():
            _download(url, archive)
        else:
            CONSOLE_LOGGER.info("Using existing JDK archive at %s", archive)

        with zipfile.ZipFile(archive) as package:
            CONSOLE_LOGGER.info("Extracting JDK to %s", jdk_directory)
            package.extractall(jdk_directory)

        if not list(jdk_directory.glob("**/java.exe")):
            raise OSError("The downloaded JDK contains no java.exe.")

        java_candidates = sorted(jdk_directory.glob("**/java.exe"))

    if len(java_candidates) == 0:
        raise OSError("Failed to locate java.exe after extracting the JDK.")
    elif len(java_candidates) > 1:
        CONSOLE_LOGGER.info("Multiple java.exe files found, using the first one: %s", java_candidates[0])
    else:
        CONSOLE_LOGGER.info("Located java.exe at %s", java_candidates[0])

    return java_candidates[0]
