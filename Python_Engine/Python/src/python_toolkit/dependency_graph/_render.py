"""Terminal, Markdown, SVG, HTML and GraphML views of a scanned dependency graph."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path
from string import Template

from . import _analyse as analyse
from ._scan import REQUIRED, Edge, ScanResult

HTML_TEMPLATE = Path(__file__).parent / "graph.html.tmpl"

_NODE_HEIGHT = 34
_LAYER_GAP = 130
_NODE_GAP = 28
_MARGIN = 90
_LEGEND_HEIGHT = 30
_CHARACTER_WIDTH = 7.4
_EDGE_COLOUR = "#8795a5"
_CYCLE_COLOUR = "#c0392b"

_SVG_STYLE = f"""
text {{ font: 13px Segoe UI, Arial, sans-serif; fill: #1f2933; }}
.node rect {{ fill: #eef2f7; stroke: #52667a; }}
.node.cycle rect {{ fill: #fdecea; stroke: {_CYCLE_COLOUR}; stroke-width: 2; }}
.node.isolated rect {{ fill: #ffffff; stroke-dasharray: 4 3; }}
.edge {{ fill: none; stroke: {_EDGE_COLOUR}; stroke-width: 1.2; opacity: 0.75; marker-end: url(#arrow); }}
.edge.cycle {{ stroke: {_CYCLE_COLOUR}; marker-end: url(#arrow-cycle); }}
.edge.deferred {{ stroke-dasharray: 7 4; }}
.edge.declared {{ stroke-dasharray: 2 3; }}
"""


def _names(names: object) -> str:
    return ", ".join(sorted(names)) or "none"


def _count(number: int, singular: str, plural: str) -> str:
    return f"{number} {singular if number == 1 else plural}"


def _headline(result: ScanResult) -> str:
    packages = _count(len(result.packages), "package", "packages")
    return f"{packages}, {_count(len(result.edges), 'dependency', 'dependencies')}"


def _cycle_sections(result: ScanResult) -> list[tuple[str, list[list[str]]]]:
    return [
        ("declared metadata only", analyse.cycles(analyse.build_graph(result, lambda e: bool(e.declared)))),
        ("import-time", analyse.cycles(analyse.build_graph(result, lambda e: e.import_time))),
        ("all dependencies", analyse.cycles(analyse.build_graph(result))),
    ]


def _cycle_lines(found: list[list[str]]) -> str:
    return "; ".join(", ".join(cycle) for cycle in found) or "none"


def _evidence(edge: Edge) -> str:
    """An example of where a dependency comes from, preferring an import-time import."""
    if not edge.imports:
        return "declared in pyproject.toml, not imported"
    ref = min(edge.imports, key=lambda r: (r.deferred, r.file, r.line))
    return f"{ref.file}:{ref.line}" + (" (deferred)" if ref.deferred else "")


def summary_text(result: ScanResult) -> str:
    """A short summary for the terminal."""
    graph = analyse.build_graph(result)
    lines = [f"Scanned {result.directory}", _headline(result)]

    core = analyse.core_packages(graph)[:5]
    if core:
        width = max(len("Core packages"), *(len(row[0]) for row in core)) + 2
        lines += ["", f"{'Core packages'.ljust(width + 2)}direct users  transitive users"]
        lines += [f"  {name.ljust(width)}{direct:>12}  {total:>16}" for name, direct, total in core]

    lines.append("")
    sections = _cycle_sections(result)
    if any(found for _, found in sections):
        lines.append("Cycles")
        lines += [f"  {label}: {_cycle_lines(found)}" for label, found in sections]
    else:
        lines.append("Cycles: none")

    lines += [f"Unreferenced: {_names(analyse.unreferenced(graph))}", f"Isolated: {_names(analyse.isolated(graph))}"]
    if analyse.undeclared(result):
        lines.append(f"Imported but not declared: {len(analyse.undeclared(result))} (see report.md)")
    if result.not_analysed:
        lines.append(f"Not analysed (no pyproject.toml): {_names(result.not_analysed)}")
    if result.unparsed:
        count = _count(len(result.unparsed), "file", "files")
        lines.append(f"Approximated: {count} could not be parsed by this Python version")
    lines += [f"Warning: {warning}" for warning in result.warnings]
    return "\n".join(lines)


def package_text(result: ScanResult, name: str) -> str:
    """What depends on a package, what it depends on, and whether it can be extracted."""
    graph = analyse.build_graph(result)
    users = analyse.reverse(graph)
    needs = analyse.reachable(graph, name)
    found = analyse.cycles(graph)
    cycle = next((c for c in found if name in c), None)

    if cycle:
        verdict = f"blocked: first break the cycle with {_names(set(cycle) - {name})}"
    elif not needs:
        verdict = "standalone: depends on no other scanned package"
    else:
        count = _count(len(needs), "package", "packages")
        verdict = f"not blocked by a cycle; take the {count} it needs with it"
        if any(set(c) <= needs for c in found):
            verdict += " (these include a cycle)"

    lines = [
        name,
        f"Used directly by : {_names(users[name])}",
        f"Used in total by : {_names(analyse.reachable(users, name))}",
        f"Uses directly    : {_names(graph[name])}",
        f"Needs in total   : {_names(needs)}",
        f"Extraction       : {verdict}",
    ]
    if graph[name]:
        lines += ["", "Direct dependencies"]
        lines += [f"  {target}: {_evidence(result.edges[name, target])}" for target in sorted(graph[name])]
    return "\n".join(lines)


def markdown_report(result: ScanResult) -> str:
    """The full review report."""
    graph = analyse.build_graph(result)
    users = analyse.reverse(graph)
    lines = [
        "# Python package dependencies",
        "",
        f"Scanned `{result.directory}`: {_headline(result)}.",
        "",
        "![Dependency graph](graph.svg)",
        "",
        "## Core packages",
        "",
    ]
    core = analyse.core_packages(graph)
    if core:
        lines += ["| Package | Direct users | Transitive users |", "|---|---:|---:|"]
        lines += [f"| {name} | {direct} | {total} |" for name, direct, total in core]
    else:
        lines.append("No package is used by another.")

    lines += ["", "## Circular dependencies", ""]
    lines += [f"- **{label}:** {_cycle_lines(found)}" for label, found in _cycle_sections(result)]
    for cycle in analyse.cycles(graph):
        lines += ["", f"Links within the cycle of {', '.join(cycle)}:", ""]
        lines += [
            f"- {source} -> {target}: `{_evidence(edge)}`"
            for (source, target), edge in sorted(result.edges.items())
            if source in cycle and target in cycle
        ]

    lines += [
        "",
        "## Orphans",
        "",
        f"- **Isolated** (no links either way): {_names(analyse.isolated(graph))}",
        f"- **Unreferenced** (uses others, nothing uses it): {_names(analyse.unreferenced(graph))}",
        "",
        "## Packages",
        "",
        "| Package | Uses directly | Used directly by |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {_names(graph[name])} | {_names(users[name])} |" for name in sorted(graph)]

    lines += ["", "## Declared and imported dependencies that disagree", ""]
    mismatches = [
        f"- Imported but not declared: {source} -> {target} (`{_evidence(result.edges[source, target])}`)"
        for source, target in analyse.undeclared(result)
    ]
    for source, target in analyse.unused(result):
        groups = result.edges[source, target].declared
        where = "" if REQUIRED in groups else f" (extra: {_names(groups)})"
        mismatches.append(f"- Declared but not imported: {source} -> {target}{where}")
    lines += mismatches or ["None."]

    notes = [f"- Not analysed (no pyproject.toml): {name}" for name in result.not_analysed]
    notes += [f"- Could not be parsed, imports approximated: `{path}`" for path in result.unparsed]
    notes += [f"- {warning}" for warning in result.warnings]
    if notes:
        lines += ["", "## Notes", "", *notes]
    return "\n".join(lines) + "\n"


def _layout(result: ScanResult) -> tuple[dict[str, tuple[float, float]], float, float, float]:
    """Node centres in layers, with the most depended-upon packages at the bottom.

    Members of a cycle share a layer. Returns the positions, node width, drawing width and drawing height.
    """
    graph = analyse.build_graph(result)
    layer: dict[str, int] = {}
    for component in analyse.strongly_connected_components(graph):
        below = [layer[t] for name in component for t in graph[name] if t not in component]
        for name in component:
            layer[name] = 1 + max(below, default=-1)

    rows: list[list[str]] = [[] for _ in range(1 + max(layer.values(), default=0))]
    for name in sorted(layer):
        rows[layer[name]].append(name)

    node_width = max((len(name) for name in graph), default=10) * _CHARACTER_WIDTH + 24
    step = node_width + _NODE_GAP
    width = max(640, 2 * _MARGIN + step * max(len(row) for row in rows))
    height = _LEGEND_HEIGHT + 2 * _MARGIN + _LAYER_GAP * (len(rows) - 1) + _NODE_HEIGHT

    positions: dict[str, tuple[float, float]] = {}
    for depth, row in enumerate(rows):
        # order each layer by the average position of its dependencies below, to reduce crossings
        centres = {}
        for name in row:
            below = [positions[t][0] for t in graph[name] if t in positions]
            centres[name] = sum(below) / len(below) if below else width / 2
        left = (width - step * len(row)) / 2 + step / 2
        y = height - _MARGIN - _NODE_HEIGHT / 2 - depth * _LAYER_GAP
        for column, name in enumerate(sorted(row, key=lambda n: (centres[n], n))):
            positions[name] = (left + column * step, y)
    return positions, node_width, width, height


def _edge_path(start: tuple[float, float], end: tuple[float, float], node_width: float) -> str:
    (x1, y1), (x2, y2) = start, end
    half = _NODE_HEIGHT / 2
    if y1 == y2:  # within a layer: arc above when pointing right, below when pointing left
        side = -1 if x2 > x1 else 1
        y1 += side * half
        offset = node_width * (0.2 if x2 > x1 else -0.2)
        x1, x2 = x1 + offset, x2 - offset
        bend = y1 + side * min(24 + abs(x2 - x1) * 0.15, _MARGIN)
        controls = (x1, bend, x2, bend)
        y2 = y1
    else:
        direction = 1 if y2 > y1 else -1
        y1 += direction * half
        y2 -= direction * half
        middle = (y1 + y2) / 2
        controls = (x1, middle, x2, middle)
    c1x, c1y, c2x, c2y = controls
    return f"M {x1:.1f} {y1:.1f} C {c1x:.1f} {c1y:.1f}, {c2x:.1f} {c2y:.1f}, {x2:.1f} {y2:.1f}"


def svg(result: ScanResult) -> str:
    """A layered diagram: arrows point from a package to the package it depends on."""
    positions, node_width, width, height = _layout(result)
    graph = analyse.build_graph(result)
    cycle_of = {name: number for number, cycle in enumerate(analyse.cycles(graph)) for name in cycle}
    alone = set(analyse.isolated(graph))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}">',
        f"<style>{_SVG_STYLE}</style>",
        "<defs>",
    ]
    for marker, colour in (("arrow", _EDGE_COLOUR), ("arrow-cycle", _CYCLE_COLOUR)):
        parts.append(
            f'<marker id="{marker}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{colour}"/></marker>'
        )
    parts += [
        "</defs>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="12" y="18">Arrows point to the dependency. Red: cycle.</text>',
        '<text x="12" y="36">Dashed: deferred import. Dotted: declared only.</text>',
    ]
    for (source, target), edge in sorted(result.edges.items()):
        classes = ["edge"]
        if source in cycle_of and cycle_of[source] == cycle_of.get(target):
            classes.append("cycle")
        if not edge.imports:
            classes.append("declared")
        elif not edge.import_time:
            classes.append("deferred")
        parts.append(
            f'<path class="{" ".join(classes)}" data-source="{escape(source)}" data-target="{escape(target)}" '
            f'd="{_edge_path(positions[source], positions[target], node_width)}">'
            f"<title>{escape(f'{source} -> {target}: {_evidence(edge)}')}</title></path>"
        )
    for name, (x, y) in sorted(positions.items()):
        classes = "node" + (" cycle" if name in cycle_of else "") + (" isolated" if name in alone else "")
        parts.append(
            f'<g class="{classes}" data-name="{escape(name)}">'
            f'<rect x="{x - node_width / 2:.1f}" y="{y - _NODE_HEIGHT / 2:.1f}" width="{node_width:.1f}" '
            f'height="{_NODE_HEIGHT}" rx="6"/>'
            f'<text x="{x:.1f}" y="{y + 4.5:.1f}" text-anchor="middle">{escape(name)}</text></g>'
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def html(result: ScanResult) -> str:
    """A self-contained page showing the diagram; clicking a package highlights its dependencies and users."""
    details = {name: package_text(result, name) for name in result.packages}
    template = Template(HTML_TEMPLATE.read_text(encoding="utf-8"))
    return template.substitute(
        headline=escape(f"{_headline(result)} in {result.directory}"),
        svg=svg(result),
        details=json.dumps(details).replace("<", "\\u003c"),
    )


def graphml(result: ScanResult) -> str:
    """The graph in GraphML, for tools such as yEd or Gephi."""
    root = ET.Element("graphml", xmlns="http://graphml.graphdrawing.org/xmlns")
    for key, kind in (("declared", "string"), ("imports", "int"), ("import_time", "boolean")):
        ET.SubElement(root, "key", {"id": key, "for": "edge", "attr.name": key, "attr.type": kind})
    graph = ET.SubElement(root, "graph", edgedefault="directed")
    for name in sorted(result.packages):
        ET.SubElement(graph, "node", id=name)
    for (source, target), edge in sorted(result.edges.items()):
        element = ET.SubElement(graph, "edge", source=source, target=target)
        values = {
            "declared": ",".join(sorted(edge.declared)),
            "imports": str(len(edge.imports)),
            "import_time": str(edge.import_time).lower(),
        }
        for key, value in values.items():
            ET.SubElement(element, "data", key=key).text = value
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"
