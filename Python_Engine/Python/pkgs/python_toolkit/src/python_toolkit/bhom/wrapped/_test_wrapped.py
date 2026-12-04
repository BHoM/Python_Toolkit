"""A method registered for testing the C#-callable wrapper (see ``python_toolkit.bhom.run_wrapped``)."""

from ..decorators import bhom_wrapper


@bhom_wrapper.bhom_callable("test")
def echo_geometry(geometry, **kwargs):
    """Set the x coordinate of the given geometry to 20 and return it."""
    geometry.x = 20
    return geometry
