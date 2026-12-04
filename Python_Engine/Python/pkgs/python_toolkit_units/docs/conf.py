"""Sphinx configuration (build with ``uv run --group docs sphinx-build docs docs/_build/html``)."""

import importlib.metadata

project = "python_toolkit_units"
author = "BHoM"
copyright = "BHoM"
try:
    release = importlib.metadata.version("python_toolkit_units")
except importlib.metadata.PackageNotFoundError:
    release = "0.0.0"

extensions = [
    "autoapi.extension",
    "myst_parser",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

autoapi_type = "python"
autoapi_dirs = ["../src"]
autoapi_options = ["members", "undoc-members", "show-inheritance", "show-module-summary"]
napoleon_google_docstring = True
napoleon_numpy_docstring = False
suppress_warnings = ["autoapi.python_import_resolution"]

html_theme = "furo"
html_title = project
