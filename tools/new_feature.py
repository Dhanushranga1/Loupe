#!/usr/bin/env python3
"""Scaffold a feature slice from tools/templates.

    new_feature.py <name>            server and Lens slices
    new_feature.py <name> --server   server only
    new_feature.py <name> --lens     Lens only
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = Path(__file__).resolve().parent / "templates"
NAME_PATTERN = re.compile(r"[a-z][a-z0-9]*([_-][a-z0-9]+)*")


def name_forms(name: str) -> dict[str, str]:
    words = re.split(r"[_-]", name)
    return {
        "snake": "_".join(words),
        "kebab": "-".join(words),
        "pascal": "".join(word.capitalize() for word in words),
        "title": " ".join(words).capitalize(),
    }


def fill(text: str, forms: dict[str, str]) -> str:
    # Plain replacement, not str.format: the templates are full of literal braces.
    for key, value in forms.items():
        text = text.replace("{" + key + "}", value)
    return text


def planned_files(side: str, destination: Path, forms: dict[str, str]) -> dict[Path, str]:
    source = TEMPLATES / side
    return {
        destination / fill(str(template.relative_to(source)).removesuffix(".tmpl"), forms): fill(
            template.read_text(encoding="utf-8"), forms
        )
        for template in sorted(source.rglob("*.tmpl"))
    }


def create_feature(name: str, sides: list[str], root: Path = ROOT) -> list[Path]:
    if not NAME_PATTERN.fullmatch(name):
        raise ValueError(f"Use lowercase words joined by - or _, not {name!r}.")
    forms = name_forms(name)
    destinations = {
        "server": root / "mcp_server" / "loupe_mcp_server" / "features" / forms["snake"],
        "lens": root / "lens" / "src" / "features" / forms["kebab"],
    }
    taken = [str(destinations[side]) for side in sides if destinations[side].exists()]
    if taken:
        raise ValueError(f"Already exists: {', '.join(taken)}")
    files: dict[Path, str] = {}
    for side in sides:
        files |= planned_files(side, destinations[side], forms)
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return list(files)


def wiring_steps(name: str, sides: list[str]) -> list[str]:
    forms = name_forms(name)
    steps = []
    if "server" in sides:
        steps.append(fill("Add `{snake}.router.router` to ROUTERS in features/__init__.py.", forms))
        steps.append("Exposing it as an MCP tool needs approval (include_operations in main.py).")
    if "lens" in sides:
        steps.append(fill("Add a route for {pascal}Page in lens/src/App.tsx and a link in Layout.tsx.", forms))
    return [*steps, "Run: python3 tools/module_map.py"]


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Scaffold a feature slice.")
    parser.add_argument("name")
    side = parser.add_mutually_exclusive_group()
    side.add_argument("--server", action="store_true")
    side.add_argument("--lens", action="store_true")
    options = parser.parse_args(arguments)
    sides = ["server"] if options.server else ["lens"] if options.lens else ["server", "lens"]
    try:
        created = create_feature(options.name, sides)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print("Created:", *(path.relative_to(ROOT) for path in created), sep="\n  ")
    print("Next:", *wiring_steps(options.name, sides), sep="\n  ")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
