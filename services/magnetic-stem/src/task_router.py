"""
PyraClaw Magnetic Stem — Task Router
======================================
Priority-ordered task queue with event-driven submission.
Tasks are sorted by priority key (critical=0 … low=3).

DD7 International GmbH | Patent: PCT/EP2025/080977
DOI: 10.5281/zenodo.18910246
"""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


# Priority name → sort key (lower = higher priority)
_PRIORITY_MAP: Dict[str, int] = {
    "critical": 0,
    "high": 1,
    "normal": 2,
    "low": 3,
}


@dataclass
class RoutedTask:
    """A single task in the priority queue."""

    task_id: str
    agent_id: int
    task_type: str
    priority: str
    payload: Dict[str, Any]
    queued_at: float

    @property
    def _priority_key(self) -> int:
        """Numeric sort key — lower is higher priority."""
        return _PRIORITY_MAP.get(self.priority, 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "agent_id": self.agent_id,
            "task_type": self.task_type,
            "priority": self.priority,
            "priority_key": self._priority_key,
            "payload": self.payload,
            "queued_at": self.queued_at,
        }


class TaskRouter:
    """Event-driven task router with priority ordering."""

    def __init__(
        self,
        queue_dir: Optional[Path] = None,
        metrics: Any = None,
    ) -> None:
        self._queue_dir = queue_dir or Path(
            os.environ.get("TASK_QUEUE_PATH", "/tmp/tasks")
        )
        self._queue_dir.mkdir(parents=True, exist_ok=True)
        self._metrics = metrics
        self._queue: List[RoutedTask] = []

    # ── Submit from event ────────────────────────────────────────────────
    def submit_from_event(
        self, event_type: str, data: Dict[str, Any]
    ) -> RoutedTask:
        """
        Create and enqueue a task from a runtime event.

        Automatically maps event types to task types and extracts
        agent_id and priority from the event data.
        """
        task = RoutedTask(
            task_id=str(uuid.uuid4())[:12],
            agent_id=data.get("agent_id", 0),
            task_type=event_type,
            priority=data.get("priority", "normal"),
            payload=data,
            queued_at=time.time(),
        )
        self._queue.append(task)
        self._queue.sort(key=lambda t: t._priority_key)

        # Persist to disk
        out = self._queue_dir / f"task-{task.task_id}.json"
        out.write_text(json.dumps(task.to_dict(), indent=2), encoding="utf-8")

        if self._metrics:
            self._metrics.inc("tasks_queued")

        return task

    # ── Drain ────────────────────────────────────────────────────────────
    def next_task(self) -> Optional[RoutedTask]:
        """Pop the highest-priority task, or None."""
        if self._queue:
            return self._queue.pop(0)
        return None

    def pending_count(self) -> int:
        return len(self._queue)
