"""REST for the Locate page (WEB_API.md section 15). Steps and state go out as WebSocket events."""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from ..recorder.forms import PSEUDONYM_RE
from ..recorder.recording import RecordError
from .locate import Locator
from .person import STRANGER


class LocateSettingsBody(BaseModel):
    swap_sides: bool


class CheckTruthBody(BaseModel):
    person: str | None = None  # a pseudonym, "stranger", or null to stop checking
    pace: Literal["slow", "normal", "fast"] | None = None


def register_locate_routes(app: FastAPI, loc: Locator) -> None:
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
