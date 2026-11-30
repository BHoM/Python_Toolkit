"""BHoM-styled tkinter windows and widgets (requires the "ui" extra: ``python_toolkit[ui]``)."""

from .._optional import require_extra

require_extra("ui", "tkinter", "matplotlib", "PIL")

from .bhom_base_child_window import BHoMBaseChildWindow
from .theming import (
    DARK,
    LIGHT,
    TclTheme,
    ThemeManager,
)
from .widgets import (
    BHoMBaseWidget,
    CalendarWidget,
    CheckboxSelection,
    CmapSelector,
    ColourPicker,
    DropDownSelection,
    FigureContainer,
    MultiBoxSelection,
    PackingOptions,
    PathSelector,
    RadioSelection,
    ScrollableListBox,
    ValidatedEntryBox,
)
from .windows import (
    BHoMModalWindow,
    DirectoryFileSelector,
    LandingPage,
    ProcessingWindow,
    WarningBox,
)

__all__ = [
    "BHoMBaseChildWindow",
    "BHoMBaseWidget",
    "BHoMModalWindow",
    "CalendarWidget",
    "CheckboxSelection",
    "CmapSelector",
    "ColourPicker",
    "DirectoryFileSelector",
    "DropDownSelection",
    "FigureContainer",
    "LandingPage",
    "MultiBoxSelection",
    "PackingOptions",
    "PathSelector",
    "ProcessingWindow",
    "RadioSelection",
    "ScrollableListBox",
    "TclTheme",
    "ThemeManager",
    "ValidatedEntryBox",
    "WarningBox",
]
