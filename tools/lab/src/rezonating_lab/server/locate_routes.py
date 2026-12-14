"""REST for the Locate page (WEB_API.md section 15). Steps and state go out as WebSocket events."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from ..recorder.forms import PSEUDONYM_RE
from ..recorder.recording import RecordError
from .locate import Locator
from .person import STRANGER, RefitError


class LocateSettingsBody(BaseModel):
    swap_sides: bool


class CheckTruthBody(BaseModel):
    person: str | None = None  # a pseudonym, "stranger", or null to stop checking
    pace: Literal["slow", "normal", "fast"] | None = None


class EnrolBody(BaseModel):
    person: str | None = None  # a pseudonym, or null to stop enrolling
    pace: Literal["slow", "normal", "fast"] | None = None


class RefitBody(BaseModel):
    with_day1: bool = False


def register_locate_routes(app: FastAPI, loc: Locator, data_root: Callable[[], Path | None] | None = None) -> None:
    def changed() -> dict:
        loc._pace_mtime = None  # pace.json may have been rewritten within the same mtime tick
        loc._load_pace()
        loc.publish_state()
        return loc.view()

    @app.post("/api/locate/enrol")
    async def locate_enrol(body: EnrolBody):
        p = body.person
        if p is not None and not PSEUDONYM_RE.match(p):
            raise RecordError("bad_person", "person: a pseudonym (P1, P2, ...) or null", http=422)
        loc.person.set_enrol(p, body.pace)
        return changed()

    @app.post("/api/locate/enrol/undo")
    async def locate_enrol_undo():
        if loc.person.undo_enrol_walk() is None:
            raise RecordError("nothing_to_undo", "no enrolled walk to drop", http=409)
        return changed()

    @app.post("/api/locate/enrol/clear")
    async def locate_enrol_clear():
        loc.person.clear_enrol()
        return changed()

    @app.post("/api/locate/enrol/refit")
    async def locate_enrol_refit(body: RefitBody):
        root = data_root() if data_root is not None else None
        try:
            await asyncio.to_thread(loc.person.refit, body.with_day1, root)
        except RefitError as exc:
            loc.publish_state()
            raise RecordError("refit_failed", str(exc), http=409) from exc
        return changed()

    @app.post("/api/locate/enrol/undo-refit")
    async def locate_enrol_undo_refit():
        if not loc.person.restore_previous():
            raise RecordError("nothing_to_undo", "no model from before a refit", http=409)
        return changed()

    @app.get("/api/locate")
    async def locate_view():
        return loc.view()

    @app.post("/api/locate/settings")
    async def locate_settings(body: LocateSettingsBody):
        return loc.set_swap(body.swap_sides)

    @app.post("/api/locate/baseline")
    async def locate_baseline():
        v = loc.save_baseline()
        if v is None:
            raise RecordError("no_signal", "No signal yet: connect the node first.", http=409)
        return v

    @app.post("/api/locate/clear")
    async def locate_clear():
        return loc.clear()

    @app.post("/api/locate/check")
    async def locate_check(body: CheckTruthBody):
        p = body.person
        if p is not None and p != STRANGER and not PSEUDONYM_RE.match(p):
            raise RecordError("bad_person", "person: a pseudonym (P1, P2, ...), stranger, or null", http=422)
        loc.person.set_truth(p, body.pace)
        loc.publish_state()
        return loc.view()

    @app.post("/api/locate/check/reset")
    async def locate_check_reset():
        loc.person.reset_check()
        loc.publish_state()
        return loc.view()
