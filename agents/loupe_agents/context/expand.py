"""Widen a search's hits to the other symbols in the files those hits came from."""

from __future__ import annotations

from collections.abc import Sequence

from .server import LoupeServer, SymbolHit


def _is_test_file(path: str) -> bool:
    return "/tests/" in f"/{path}" or path.rsplit("/", 1)[-1].startswith("test_")


def with_file_siblings(hits: Sequence[SymbolHit], server: LoupeServer, max_files: int) -> list[SymbolHit]:
    """`hits` first, unchanged and in order, then the other symbols of the `max_files` best-ranked source files.
    Test files are not expanded: they match task words often, are large, and are rarely what an agent needs first.

    The right file is found far more often than the right function inside it, so a
    token cap, not the search ranking, decides how much of those files is included.
    """
    files = [path for path in dict.fromkeys(hit.file_path for hit in hits) if not _is_test_file(path)][:max_files]
    known = {hit.id for hit in hits}
    siblings = [sibling for path in files for sibling in server.outline(path) if sibling.id not in known]
    return [*hits, *siblings]
