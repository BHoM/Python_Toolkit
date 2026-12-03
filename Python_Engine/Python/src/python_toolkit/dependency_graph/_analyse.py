"""Questions about a scanned dependency graph: dependents, cycles, core and orphaned packages."""

from __future__ import annotations

from collections.abc import Callable

from ._scan import Edge, ScanResult

Graph = dict[str, set[str]]


def build_graph(result: ScanResult, include: Callable[[Edge], bool] = lambda edge: True) -> Graph:
    """A mapping of each package to the packages it directly depends on.

    Args:
        result: The scan result.
        include: Selects the edges to include.

    Returns:
        The graph, with an entry for every package.
    """
    graph: Graph = {name: set() for name in result.packages}
    for (source, target), edge in result.edges.items():
        if include(edge):
            graph[source].add(target)
    return graph


def reverse(graph: Graph) -> Graph:
    """The graph with every edge reversed, mapping each package to its direct users."""
    reversed_graph: Graph = {name: set() for name in graph}
    for source, targets in graph.items():
        for target in targets:
            reversed_graph[target].add(source)
    return reversed_graph


def reachable(graph: Graph, start: str) -> set[str]:
    """Every package reachable from ``start``, excluding itself."""
    seen: set[str] = set()
    queue = [start]
    while queue:
        for target in graph[queue.pop()]:
            if target not in seen:
                seen.add(target)
                queue.append(target)
    seen.discard(start)
    return seen


def strongly_connected_components(graph: Graph) -> list[list[str]]:
    """Tarjan's algorithm. Components are returned with dependencies before the packages that use them."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    components: list[list[str]] = []

    def visit(node: str) -> None:
        index[node] = low[node] = len(index)
        stack.append(node)
        for target in sorted(graph[node]):
            if target not in index:
                visit(target)
                low[node] = min(low[node], low[target])
            elif target in stack:
                low[node] = min(low[node], index[target])
        if low[node] == index[node]:
            position = stack.index(node)
            components.append(sorted(stack[position:]))
            del stack[position:]

    for node in sorted(graph):
        if node not in index:
            visit(node)
    return components


def cycles(graph: Graph) -> list[list[str]]:
    """Groups of packages that depend on each other, directly or indirectly."""
    return sorted(c for c in strongly_connected_components(graph) if len(c) > 1)


def core_packages(graph: Graph) -> list[tuple[str, int, int]]:
    """Used packages as (name, direct users, transitive users), most depended upon first."""
    users = reverse(graph)
    ranked = [(name, len(users[name]), len(reachable(users, name))) for name in graph if users[name]]
    return sorted(ranked, key=lambda row: (-row[2], -row[1], row[0]))


def isolated(graph: Graph) -> list[str]:
    """Packages with no dependency links in either direction."""
    users = reverse(graph)
    return sorted(name for name in graph if not graph[name] and not users[name])


def unreferenced(graph: Graph) -> list[str]:
    """Packages which use others but which nothing uses."""
    users = reverse(graph)
    return sorted(name for name in graph if graph[name] and not users[name])


def undeclared(result: ScanResult) -> list[tuple[str, str]]:
    """Dependencies which are imported but not declared in pyproject.toml."""
    return sorted(key for key, edge in result.edges.items() if edge.imports and not edge.declared)


def unused(result: ScanResult) -> list[tuple[str, str]]:
    """Dependencies which are declared but never imported."""
    return sorted(
        (source, target)
        for (source, target), edge in result.edges.items()
        if not edge.imports and result.packages[source].source is not None
    )
