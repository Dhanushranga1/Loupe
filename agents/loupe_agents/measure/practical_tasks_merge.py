"""The task set of decision 0018. Fixed before any strategy ran on it; do not edit to fit results."""

from __future__ import annotations

from .practical_tasks import PracticalTask

MERGE_TASKS = (
    PracticalTask("Warn when an endpoint does not declare what it returns", ("check_missing_response_model",)),
    PracticalTask("Group related symbols into modules automatically", ("compute_clusters",)),
    PracticalTask(
        "Make the importance score depend on the current question instead of the whole repo",
        ("compute_personalized_pagerank",),
    ),
    PracticalTask("Learn how this project usually handles errors", ("mine_error_handling",)),
    PracticalTask("Decide whether a decorated function is a web endpoint", ("looks_like_http_route",)),
    PracticalTask(
        "Split historical tasks into older ones for training and newer ones for testing", ("temporal_split",)
    ),
    PracticalTask("Work out which symbols belong to the area the user is working in", ("resolve_scope_membership",)),
    PracticalTask("Give every symbol a stable unique identifier", ("compute_symbol_id",)),
    PracticalTask("Turn user ratings into a training label for the ranker", ("resolve_training_label",)),
    PracticalTask("Record what each API endpoint accepts and returns", ("extract_route_contracts",)),
    PracticalTask(
        "Pull out facts about how this codebase is written, for the project instructions file",
        ("compute_convention_facts",),
    ),
    PracticalTask("Measure how much two groups of symbols overlap", ("jaccard_similarity",)),
)
