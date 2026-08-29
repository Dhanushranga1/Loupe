"""Untested high-impact symbols: risky code with a large blast radius and no linked test.

Composes two capabilities that already exist in this codebase rather than
inventing a third: E1's underlying "how many things call this, directly and
transitively" traversal (`graph/impact.py`'s `analyze_impact` also uses it),
and the same `TESTS`-edge-only `expand_dependencies` query
`ledger/build_ledger.py`'s `_has_linked_test` already uses for "does anything
test this" — any confidence level counts, same as there, since this is "is
there a linked test at all," not a confidence gate. `graph` must already
have `link_tests` (E2) run on it, same precondition as every other
TESTS-edge consumer in this codebase.

Calls `expand_dependencies` directly rather than going through
`analyze_impact`, deliberately: this module only ever needs the *count* of
direct+transitive callers, not `analyze_impact`'s full `ImpactReport` (hub
warnings, affected-route counting, direct/transitive split). Measured on
this repo's own ~1,360-symbol graph, going through `analyze_impact` cost
~1.0s for the whole pass; calling `expand_dependencies` directly costs
~0.008s for byte-identical output — a ~130x difference, almost entirely
`analyze_impact`'s `hub_threshold()` recomputing mean+stdev over the full
PageRank table on *every one* of the N calls (effectively O(N²) work this
caller never asked for), plus a redundant depth=1 traversal and per-symbol
route-shape checks that go straight into fields nothing here reads. Real
regression risk if `analyze_impact`'s traversal semantics ever diverge from
plain `expand_dependencies` — there is no such divergence today (verified:
`analyze_impact`'s own impact_size is exactly
`len(expand_dependencies(depth=2, direction="incoming"))`, since
`directly_affected` is always a subset of the depth=2 traversal) — but if
that stops being true, this module's own test suite (byte-for-byte
comparison fixtures) would need revisiting alongside it.
"""

from __future__ import annotations

import networkx as nx

from loupe_core.parsing.schema import Symbol

from .builder import EdgeType
from .traversal import expand_dependencies


def _has_linked_test(graph: nx.DiGraph, symbol_id: str) -> bool:
    return bool(expand_dependencies(graph, symbol_id, depth=1, direction="incoming", edge_type=EdgeType.TESTS))


def find_untested_high_impact_symbols(
    graph: nx.DiGraph,
    symbols_by_id: dict[str, Symbol],
    min_impact: int = 1,
) -> list[tuple[str, int]]:
    """(symbol_id, impact_size) pairs for every symbol with no linked test and an impact_size
    (direct + transitive callers within depth=2, incoming direction — E1's own bound) at or
    above `min_impact`. Sorted by impact_size descending, ties broken by symbol_id for
    deterministic output — the same stability bar every other graph pass in this codebase
    holds itself to.
    """
    results: list[tuple[str, int]] = []
    for symbol_id in symbols_by_id:
        if _has_linked_test(graph, symbol_id):
            continue
        impact_size = len(expand_dependencies(graph, symbol_id, depth=2, direction="incoming"))
        if impact_size >= min_impact:
            results.append((symbol_id, impact_size))

    return sorted(results, key=lambda pair: (-pair[1], pair[0]))
