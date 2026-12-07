"""Bounded asynchronous relay queue with LRU deduplication, back-pressure, retries & DLQ."""

from __future__ import annotations

import asyncio
import hashlib
import json
import random
import statistics
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Literal, Optional

from .security import redact_sensitive_payload

BackpressurePolicy = Literal["REJECT", "BLOCK"]


class QueueFullError(Exception):
    """Raised when the bounded relay queue is saturated under REJECT policy (HTTP 429)."""


class TransientDeliveryError(Exception):
    """Transient worker failure eligible for exponential back-off retry."""


@dataclass
class QueuedEnvelopeItem:
    item_id: str
    recipient: str
    kind: Literal["standard", "sealed"]
    payload: dict[str, Any]
    enqueued_at: float = field(default_factory=time.perf_counter)
    attempts: int = 0


@dataclass
class DeadLetterItem:
    item_id: str
    recipient: str
    failed_at: float
    attempts: int
    failure_reason: str
    transient: bool
    payload: dict[str, Any]


class LRUDeduplicator:
    """Bounded two-key LRU cache (item_id + SHA-256 payload digest)."""

    def __init__(self, max_entries: int = 100_000) -> None:
        self.max_entries = max_entries
        self._cache: OrderedDict[str, float] = OrderedDict()

    @staticmethod
    def fingerprint(payload: dict[str, Any]) -> str:
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def check_and_add(self, item_id: str, payload: dict[str, Any]) -> bool:
        """Return True if duplicate, False if newly inserted."""
        fp = self.fingerprint(payload)
        key_id = f"id:{item_id}"
        key_fp = f"fp:{fp}"
        if key_id in self._cache or key_fp in self._cache:
            return True
        now = time.time()
        self._cache[key_id] = now
        self._cache[key_fp] = now
        while len(self._cache) > self.max_entries:
            self._cache.popitem(last=False)
        return False

    def clear(self) -> None:
        self._cache.clear()

    def __len__(self) -> int:
        return len(self._cache)


class BoundedRelayQueue:
    """Decouples fast admission from envelope processing, mix-batching, and WebSocket delivery."""

    def __init__(
        self,
        handler: Callable[[QueuedEnvelopeItem], Awaitable[None]],
        *,
        max_size: int = 1000,
        workers: int = 2,
        policy: BackpressurePolicy = "REJECT",
        max_retries: int = 3,
        dedup_capacity: int = 100_000,
    ) -> None:
        self._handler = handler
        self.max_size = max_size
        self.worker_count = workers
        self.policy = policy
        self.max_retries = max_retries

        self._queue: asyncio.Queue[QueuedEnvelopeItem] = asyncio.Queue(maxsize=max_size)
        self._dedup = LRUDeduplicator(max_entries=dedup_capacity)
        self._recipient_locks: dict[str, asyncio.Lock] = {}
        self._workers: list[asyncio.Task] = []
        self._running = False
        self._mix_window_ms = 0

        # Accounting metrics (every submitted event reaches exactly one terminal state)
        self.submitted = 0
        self.accepted = 0
        self.completed = 0
        self.duplicates = 0
        self.rejected = 0
        self.retries = 0
        self.dead_letter_items: deque[DeadLetterItem] = deque(maxlen=500)
        self.peak_depth = 0
        self._latencies_ms: deque[float] = deque(maxlen=2000)

    def set_mix_window_ms(self, ms: int) -> None:
        self._mix_window_ms = max(0, ms)

    def _lock_for(self, recipient: str) -> asyncio.Lock:
        lock = self._recipient_locks.get(recipient)
        if lock is None:
            lock = asyncio.Lock()
            self._recipient_locks[recipient] = lock
        return lock

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._workers = [
            asyncio.create_task(self._worker_loop(i), name=f"relay-worker-{i}")
            for i in range(self.worker_count)
        ]

    async def stop(self, drain_timeout_s: float = 5.0) -> None:
        if not self._running:
            return
        try:
            await asyncio.wait_for(self._queue.join(), timeout=drain_timeout_s)
        except asyncio.TimeoutError:
            pass
        self._running = False
        for task in self._workers:
            task.cancel()
        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers.clear()

    async def enqueue(
        self,
        item_id: str,
        recipient: str,
        kind: Literal["standard", "sealed"],
        payload: dict[str, Any],
        *,
        allow_duplicate: bool = False,
        block_timeout_s: float = 2.0,
    ) -> Literal["queued", "duplicate"]:
        """Admit an envelope onto the bounded queue with deduplication and back-pressure."""
        self.submitted += 1
        if not allow_duplicate and self._dedup.check_and_add(item_id, payload):
            self.duplicates += 1
            return "duplicate"

        item = QueuedEnvelopeItem(
            item_id=item_id,
            recipient=recipient,
            kind=kind,
            payload=payload,
        )

        if self.policy == "REJECT":
            try:
                self._queue.put_nowait(item)
            except asyncio.QueueFull as exc:
                self.rejected += 1
                raise QueueFullError(
                    f"Relay queue saturated ({self.max_size} slots); back-pressure HTTP 429 applied."
                ) from exc
        else:
            try:
                await asyncio.wait_for(self._queue.put(item), timeout=block_timeout_s)
            except asyncio.TimeoutError as exc:
                self.rejected += 1
                raise QueueFullError("Relay queue blocked past timeout") from exc

        self.accepted += 1
        depth = self._queue.qsize()
        if depth > self.peak_depth:
            self.peak_depth = depth
        return "queued"

    async def _worker_loop(self, _worker_idx: int) -> None:
        rng = random.Random()
        while self._running:
            try:
                item = await self._queue.get()
            except asyncio.CancelledError:
                break

            # Optional Mix-Window Batching: gather items arriving in short mix epoch & shuffle
            batch = [item]
            if self._mix_window_ms > 0:
                await asyncio.sleep(self._mix_window_ms / 1000.0)
                while len(batch) < 16:
                    try:
                        batch.append(self._queue.get_nowait())
                    except asyncio.QueueEmpty:
                        break
                rng.shuffle(batch)

            for entry in batch:
                try:
                    await self._process_with_retries(entry)
                finally:
                    self._queue.task_done()

    async def _process_with_retries(self, item: QueuedEnvelopeItem) -> None:
        while True:
            item.attempts += 1
            try:
                async with self._lock_for(item.recipient):
                    await self._handler(item)
                elapsed_ms = (time.perf_counter() - item.enqueued_at) * 1000.0
                self._latencies_ms.append(elapsed_ms)
                self.completed += 1
                return
            except TransientDeliveryError as exc:
                if item.attempts < self.max_retries:
                    self.retries += 1
                    await asyncio.sleep(0.02 * (2 ** (item.attempts - 1)))
                    continue
                self.dead_letter_items.append(
                    DeadLetterItem(
                        item_id=item.item_id,
                        recipient=item.recipient,
                        failed_at=time.time(),
                        attempts=item.attempts,
                        failure_reason=str(exc),
                        transient=True,
                        payload=redact_sensitive_payload(item.payload),
                    )
                )
                return
            except Exception as exc:
                self.dead_letter_items.append(
                    DeadLetterItem(
                        item_id=item.item_id,
                        recipient=item.recipient,
                        failed_at=time.time(),
                        attempts=item.attempts,
                        failure_reason=str(exc),
                        transient=False,
                        payload=redact_sensitive_payload(item.payload),
                    )
                )
                return

    def get_metrics(self) -> dict[str, Any]:
        lats = sorted(self._latencies_ms)
        p50 = round(statistics.median(lats), 3) if lats else 0.0
        p95 = round(lats[int(len(lats) * 0.95) - 1], 3) if len(lats) >= 2 else p50
        dead_count = len(self.dead_letter_items)
        in_flight = self._queue.qsize()
        unaccounted = max(
            0,
            self.submitted - (self.completed + self.duplicates + self.rejected + dead_count + in_flight),
        )
        return {
            "queue_depth": in_flight,
            "capacity": self.max_size,
            "workers": self.worker_count,
            "policy": self.policy,
            "mix_window_ms": self._mix_window_ms,
            "submitted": self.submitted,
            "accepted": self.accepted,
            "completed": self.completed,
            "duplicates": self.duplicates,
            "rejected_429": self.rejected,
            "retries": self.retries,
            "dead_letter": dead_count,
            "unexplained_loss": unaccounted,
            "peak_depth": self.peak_depth,
            "p50_latency_ms": p50,
            "p95_latency_ms": p95,
            "dedup_cache_size": len(self._dedup),
            "is_durable": False,
        }

    def get_dead_letters(self) -> list[dict[str, Any]]:
        return [
            {
                "item_id": d.item_id,
                "recipient": d.recipient,
                "failed_at": d.failed_at,
                "attempts": d.attempts,
                "failure_reason": d.failure_reason,
                "transient": d.transient,
                "payload": d.payload,
            }
            for d in self.dead_letter_items
        ]

    def reset_metrics(self) -> None:
        self._dedup.clear()
        self.dead_letter_items.clear()
        self._latencies_ms.clear()
        self.submitted = 0
        self.accepted = 0
        self.completed = 0
        self.duplicates = 0
        self.rejected = 0
        self.retries = 0
        self.peak_depth = 0
