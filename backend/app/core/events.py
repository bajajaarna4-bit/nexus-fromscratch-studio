from __future__ import annotations

import asyncio
import datetime
from typing import Any, AsyncGenerator, Dict, List, Set
from pydantic import BaseModel, Field


class OrchestratorEvent(BaseModel):
    event_type: str
    run_id: str
    node_id: str | None = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
    )


class EventBus:
    """In-memory async Pub/Sub event bus for real-time WebSocket/SSE streaming."""

    def __init__(self) -> None:
        self._subscribers: Set[asyncio.Queue[OrchestratorEvent]] = set()
        self.history: List[OrchestratorEvent] = []
        self._max_history = 500

    async def publish(self, event: OrchestratorEvent) -> None:
        self.history.append(event)
        if len(self.history) > self._max_history:
            self.history = self.history[-self._max_history :]
        for q in list(self._subscribers):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass

    async def subscribe(self) -> AsyncGenerator[OrchestratorEvent, None]:
        q: asyncio.Queue[OrchestratorEvent] = asyncio.Queue(maxsize=200)
        self._subscribers.add(q)
        try:
            while True:
                event = await q.get()
                yield event
        finally:
            self._subscribers.discard(q)


global_event_bus = EventBus()
