"""The dashboard page: one skeleton for live use and for saved replays."""

from __future__ import annotations

import json
from html import escape
from typing import Any

from .page_script import SCRIPT
from .page_style import STYLE

PIPELINE = [
    ("task", "1. Task", "one line of text, nothing else"),
    ("agent", "2. Lookup agent", "a small model that decides what to look up"),
    ("tools", "3. Tools", "search, list_file, read_symbol, finish"),
    ("loupe", "4. Loupe server", "ranks and returns exact symbols"),
    ("builder", "5. Context builder", "fetches the chosen source under a token cap"),
    ("coder", "6. Coding agent", "next slice: not built yet"),
]

LEARN = """
<div class="learn">
<p><b>Why a lookup agent?</b> One search for a one-line task finds the changed code only about a quarter of the time. The agent
tries several searches and reads what it finds, then picks the symbols that matter.</p>
<p><b>Tokens.</b> Every call sends the whole conversation again, so "in" grows each call. The budget stops runaway cost.</p>
<p><b>Why exact symbols?</b> Reading whole files costs about 15 times more. The point of Loupe is to hand over only the
functions that matter.</p>
<p><b>Rejected calls.</b> Models sometimes call a tool that does not exist. The agent explains the mistake and asks again.</p>
</div>
"""


def _pipeline() -> str:
    items = "".join(
        f'<li class="node{" later" if key == "coder" else ""}" data-node="{key}"><b>{escape(name)}</b><span>{escape(hint)}</span></li>'
        for key, name, hint in PIPELINE
    )
    return f'<ol class="pipe">{items}</ol>'


def _skeleton(embedded: str) -> str:
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Loupe agent dashboard</title>'
        f'<style>{STYLE}</style></head><body><div class="top"><h1>Loupe lookup agent <span id="pill" class="pill">waiting</span></h1>'
        '<div id="task" class="task">Waiting for the run to start...</div></div>'
        '<div class="layout"><main><div id="now" class="now">Connecting...</div>'
        '<h2>Every model call</h2><div id="timeline"></div><h2 id="result-title" hidden>Result</h2><div id="result"></div></main>'
        '<aside class="side"><div class="panel"><h3>Run</h3><div id="stats"></div></div>'
        '<div class="panel"><h3>Narrowing down</h3><div id="funnel"></div></div>'
        f'<div class="panel"><h3>How the run works</h3>{_pipeline()}</div>'
        '<div class="panel"><h3>Tokens per call</h3><div id="chart"></div>'
        '<div class="meta">left: prompt, right: reply</div></div>'
        f'<div class="panel"><h3>Learn</h3>{LEARN}</div></aside></div>{embedded}<script>{SCRIPT}</script></body></html>'
    )


def live_page() -> str:
    return _skeleton("")


def replay_page(events: list[dict[str, Any]]) -> str:
    """A single file holding the whole run. `<` is escaped so the data cannot close its own tag."""
    data = json.dumps(events).replace("<", "\\u003c")
    return _skeleton(f'<script id="events" type="application/json">{data}</script>')
