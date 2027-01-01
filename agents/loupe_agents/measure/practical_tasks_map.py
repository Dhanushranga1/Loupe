"""The task set of decision 0019. Fixed before any strategy ran on it; do not edit to fit results."""

from __future__ import annotations

from .practical_tasks import PracticalTask

MAP_TASKS = (
    PracticalTask("Flag classes that do too many things", ("check_god_object",)),
    PracticalTask("Rank symbols by how many others depend on them", ("compute_pagerank",)),
    PracticalTask("Catch slow synchronous calls inside async endpoints", ("check_blocking_calls_in_async",)),
    PracticalTask("Read the columns of a database model from its code", ("extract_model_fields",)),
    PracticalTask(
        "Summarize the big pieces of the system for the project instructions", ("compute_architecture_overview",)
    ),
    PracticalTask("Learn how docstrings are usually written here", ("mine_docstrings",)),
    PracticalTask("Split identifiers like camelCase and snake_case into separate search words", ("tokenize",)),
    PracticalTask(
        "Check whether the retrieved code contains the code that was actually changed", ("chunk_containment",)
    ),
    PracticalTask("Decide what text represents a symbol when turning it into an embedding", ("embed_text_for_symbol",)),
    PracticalTask("Search using an imagined answer instead of the question", ("hyde_search",)),
    PracticalTask("Compare an API's contract before and after a change", ("diff_contracts",)),
    PracticalTask("List risky code that has no tests", ("find_untested_high_impact_symbols",)),
)
