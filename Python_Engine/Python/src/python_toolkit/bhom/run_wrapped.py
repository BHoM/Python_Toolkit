"""Entry point used by BHoM (C#) to run a registered Python method with JSON input."""

from . import wrapped  # noqa: F401  (imported for its side effect: registering bhom_callable methods)
from .decorators import bhom_wrapper


def run_wrapped(identifier: str, json: str) -> None:
    """Run a method registered with ``bhom_callable`` and print its JSON result to stdout.

    Args:
        identifier: The identifier the method was registered with.
        json: The method's keyword arguments, as a JSON string or the path to a JSON file.
    """
    method = bhom_wrapper.get_registered_method(identifier)

    print(method(__input_json__=json))
