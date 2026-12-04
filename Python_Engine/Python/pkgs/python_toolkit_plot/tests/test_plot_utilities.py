import matplotlib.pyplot as plt

from python_toolkit_plot.utilities import base64_to_image, figure_to_base64, image_to_base64


def test_figure_round_trip(tmp_path):
    """very simple test to check that base64 serialisation is working"""
    fig, ax = plt.subplots(1, 1)
    base64 = figure_to_base64(fig)
    assert isinstance(base64, str)

    path = base64_to_image(base64, image_path=tmp_path / "temp.png")
    assert path.exists()

    base64_2 = image_to_base64(path)
    path.unlink()  # make sure to clean up after ourselves
    assert base64 == base64_2
