"""Feature slices. `main.py` mounts every router listed here."""

from __future__ import annotations

from fastapi import APIRouter

ROUTERS: list[APIRouter] = []
