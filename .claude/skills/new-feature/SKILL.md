---
name: new-feature
description: Scaffold server and Lens folders for a new feature from templates. Use whenever a new feature slice is needed, instead of creating folders by hand.
---

Arguments: $ARGUMENTS (a feature name, optionally `--server` or `--lens`).

1. Run `python3 tools/new_feature.py $ARGUMENTS` from the repo root.
2. Do the wiring steps it prints. Ask before exposing anything as an MCP tool.
3. Replace the placeholder logic. Add `repo.py` only if the feature persists data.
4. Run the checks listed in CLAUDE.md.
