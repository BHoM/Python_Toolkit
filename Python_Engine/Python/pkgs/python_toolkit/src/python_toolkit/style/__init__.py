"""Shared BHoM visual styling rules, usable by any toolkit without third-party packages.

UI and plotting packages take colours, fonts and brand assets from here (and the matplotlib style sheets shipped
beside it) rather than defining their own.
"""

from pathlib import Path

_CORE_DIRECTORY = Path(__file__).resolve().parent.parent

ASSETS_DIRECTORY = _CORE_DIRECTORY / "bhom" / "assets"
LOGO_PATH = ASSETS_DIRECTORY / "BHoM_Logo.png"
ICON_PATH = ASSETS_DIRECTORY / "bhom_icon.png"

MPL_STYLE = "python_toolkit.bhom"
"""The default matplotlib style, for ``plt.style.context(MPL_STYLE)``."""
MPL_DARK_STYLE = "python_toolkit.bhom_dark"
MPL_STYLE_PATH = _CORE_DIRECTORY / "bhom.mplstyle"
MPL_DARK_STYLE_PATH = _CORE_DIRECTORY / "bhom_dark.mplstyle"

FONT_FAMILY = "Segoe UI"

COLOUR_CYCLE = (
    "#702F8A",
    "#E63187",
    "#00A9E0",
    "#FFCF04",
    "#6CC24E",
    "#EB671C",
    "#00A499",
    "#D50032",
    "#24135F",
    "#6D104E",
    "#006DA8",
    "#D06A13",
    "#5D822D",
    "#F0AC1B",
    "#1C3660",
    "#BC204B",
    "#8F72B0",
    "#FCD16D",
    "#8DB9CA",
    "#EE7837",
    "#AFC1A2",
    "#B72B77",
    "#A0D2C9",
    "#E6484D",
)
"""The categorical colour order used by the light matplotlib style."""
