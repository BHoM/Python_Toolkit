import matplotlib.pyplot as plt
import pytest

from python_toolkit_ui.bhom_base_window import BHoMBaseWindow
from python_toolkit_ui.widgets import CmapSelector
from python_toolkit_ui.widgets._cmap_sample import cmap_sample_plot


def test_preview_spans_the_bounds_with_the_requested_bins():
    figure = cmap_sample_plot("viridis", bounds=(0, 100), bins=4)

    image = figure.axes[0].get_images()[0]
    assert image.get_array()[0].tolist() == [0, 25, 50, 75]
    assert (image.norm.vmin, image.norm.vmax) == (0, 100)
    plt.close(figure)


@pytest.mark.ui
@pytest.mark.flaky(reruns=2, only_rerun=["TclError"])
def test_selecting_a_colormap_shows_its_preview():
    root = BHoMBaseWindow()
    try:
        selector = CmapSelector(root.content_frame, colormaps=["viridis", "plasma"])

        selector.set("plasma")

        assert selector.figure_widget.figure.axes[0].get_images()[0].get_cmap().name == "plasma"
    finally:
        root.destroy_root()
