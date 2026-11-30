"""Helpers for optional ("extra") dependencies."""

from importlib.util import find_spec


def require_extra(extra: str, *modules: str) -> None:
    """Raise a helpful ImportError if any module needed by an optional extra is not installed.

    Args:
        extra: The name of the python_toolkit extra providing the modules, e.g. "plot".
        *modules: Top-level module names that must be importable.

    Raises:
        ImportError: If any module is missing.
    """
    missing = [module for module in modules if find_spec(module) is None]
    if missing:
        raise ImportError(
            f"This feature requires the optional dependencies {', '.join(missing)}. "
            f'Install them with the "{extra}" extra, e.g. `uv add "python_toolkit[{extra}]"`.'
        )
