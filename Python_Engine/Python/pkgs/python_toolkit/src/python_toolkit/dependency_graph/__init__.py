"""Show how the Python packages in a folder depend on each other.

Usage (from any environment with python_toolkit installed)::

    bhom-dependency-graph                       # summary, plus report and diagrams in ./dependency-graph
    bhom-dependency-graph --package bh_wind     # what depends on a package, and can it be extracted?
    bhom-dependency-graph --fail-on-cycle       # exit with 1 if there is an import-time cycle

or equivalently ``python -m python_toolkit.dependency_graph ...``. The BHoM Python extensions directory is scanned
unless ``--directory`` is given. On Python 3.10 this needs ``python_toolkit[graph]``.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from ..scaffold import default_extensions_directory
from ._analyse import build_graph, cycles
from ._render import graphml, html, markdown_report, package_text, summary_text, svg
from ._scan import Edge, ImportRef, Package, ScanResult, normalise, scan

__all__ = ["Edge", "ImportRef", "Package", "ScanResult", "main", "scan", "write_outputs"]


def write_outputs(result: ScanResult, output: Path, include_graphml: bool = False) -> list[Path]:
    """Write the report and diagrams for a scan.

    Args:
        result: The scan result.
        output: The folder to write into, which must be outside the scanned folder.
        include_graphml: Whether to also export GraphML.

    Returns:
        The files written.

    Raises:
        ValueError: If the output folder is inside the scanned folder.
    """
    output = Path(output).resolve()
    if output.is_relative_to(result.directory):
        raise ValueError(f"The output folder {output} is inside the scanned folder; choose another with --output.")
    renderers = {"report.md": markdown_report, "graph.svg": svg, "graph.html": html}
    if include_graphml:
        renderers["graph.graphml"] = graphml
    output.mkdir(parents=True, exist_ok=True)
    written = []
    for name, render in renderers.items():
        path = output / name
        path.write_text(render(result), encoding="utf-8", newline="\n")
        written.append(path)
    return written


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="bhom-dependency-graph", description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--directory",
        type=Path,
        default=default_extensions_directory(),
        help="The folder to scan (default: the BHoM Python extensions directory).",
    )
    parser.add_argument(
        "--output", type=Path, default=Path("dependency-graph"), help="The folder to write to (default: %(default)s)."
    )
    parser.add_argument("--package", help="Only print what depends on this package and whether it can be extracted.")
    parser.add_argument("--graphml", action="store_true", help="Also export GraphML.")
    parser.add_argument("--fail-on-cycle", action="store_true", help="Exit with 1 if there is an import-time cycle.")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Command line entry point.

    Args:
        argv: The command line arguments (defaults to sys.argv).

    Returns:
        The exit code: 0 on success, 1 if ``--fail-on-cycle`` found a cycle, 2 on error.
    """
    args = _parse_args(argv)
    try:
        result = scan(args.directory)
        if args.package:
            name = normalise(args.package)
            if name not in result.packages:
                known = ", ".join(sorted(result.packages)) or "none"
                raise ValueError(f"No package called {args.package!r} was found. Packages: {known}")
            print(package_text(result, name))
        else:
            written = write_outputs(result, args.output, args.graphml)
            print(summary_text(result))
            print("\nWrote " + ", ".join(path.name for path in written) + f" to {written[0].parent}")
    except (ImportError, OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 1 if args.fail_on_cycle and cycles(build_graph(result, lambda e: e.import_time)) else 0
