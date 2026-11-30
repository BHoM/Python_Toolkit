"""Sphinx configuration (build with ``uv run --group docs sphinx-build docs docs/_build/html``)."""

import importlib.metadata

project = "Python_Toolkit"
author = "BHoM"
copyright = "BHoM"
try:
    release = importlib.metadata.version("python_toolkit")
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
# the scaffold template contains .py.tmpl files only, but exclude it explicitly to keep the API reference focused
autoapi_ignore = ["*/scaffold/template/*"]
napoleon_google_docstring = True
napoleon_numpy_docstring = False
suppress_warnings = ["autoapi.python_import_resolution"]

html_theme = "furo"
html_title = project
