import re

import pytest

from python_toolkit import style


@pytest.mark.parametrize("name", ["LOGO_PATH", "ICON_PATH", "MPL_STYLE_PATH", "MPL_DARK_STYLE_PATH"])
def test_style_assets_exist(name):
    assert getattr(style, name).is_file()


def test_colour_cycle_matches_the_matplotlib_style_sheet():
    sheet = style.MPL_STYLE_PATH.read_text(encoding="utf-8")
    cycle = re.search(r"^axes\.prop_cycle:.*\[(?P<colours>.*)\]", sheet, re.MULTILINE).group("colours")

    assert tuple(f"#{c}" for c in re.findall(r"[0-9A-F]{6}", cycle)) == style.COLOUR_CYCLE
