"""REST for the Walks page (WEB_API.md section 17). Progress goes out as the ``walks`` WebSocket event."""

from __future__ import annotations

import asyncio

from fastapi import FastAPI

from ..recorder.config import LabConfig
from ..recorder.walks import WalkForm, WalkSession, recorded_walks


def register_walk_routes(app: FastAPI, walks: WalkSession, cfg: LabConfig) -> None:
    @app.get("/api/walks")
    async def walks_view():
        return await asyncio.to_thread(walks.view)  # a start in progress holds the lock

    @app.get("/api/walks/recorded")
    async def walks_recorded():
        return {"recorded": await asyncio.to_thread(recorded_walks, cfg.data_root)}

    @app.post("/api/walks/start")
    async def walks_start(form: WalkForm):
        return await asyncio.to_thread(walks.start, form)

    @app.post("/api/walks/stop")
    async def walks_stop():
        return await asyncio.to_thread(walks.stop)

    @app.post("/api/walks/undo")
    async def walks_undo():
        return await asyncio.to_thread(walks.undo)
