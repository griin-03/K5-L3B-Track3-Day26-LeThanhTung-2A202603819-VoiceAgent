"""Đo latency tự động theo từng lượt hội thoại (Bài nâng cao C).

Ghi thời điểm ``UserStoppedSpeakingFrame`` và ``BotStartedSpeakingFrame`` qua
Pipecat ``BaseObserver``, tính độ trễ lượt (giây) và ghi vào ``logs/transcript-*.jsonl``.
Hàm thống kê (mean, p50, p90, min, max) tách riêng để CLI ``voice-agent latency`` chạy
nhanh mà không cần nạp Pipecat.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from .transcript import TranscriptLogger, read_transcript


def extract_latencies(paths: Iterable[Path]) -> list[float]:
    """Đọc mọi bản ghi ``role == 'latency'`` từ một hoặc nhiều file transcript JSONL."""
    values: list[float] = []
    for path in paths:
        for row in read_transcript(Path(path)):
            if row.get("role") == "latency" and isinstance(row.get("latency_s"), (int, float)):
                val = float(row["latency_s"])
                if val >= 0:
                    values.append(val)
    return values


def percentile(sorted_values: list[float], pct: float) -> float:
    """Tính phân vị (0..100) theo phương pháp nội suy tuyến tính trên danh sách đã sắp xếp."""
    if not sorted_values:
        raise ValueError("Danh sách rỗng, không thể tính phân vị")
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return sorted_values[lo]
    frac = rank - lo
    return sorted_values[lo] + frac * (sorted_values[hi] - sorted_values[lo])


def summarize_latencies(values: list[float]) -> dict[str, float | int]:
    """Tính count, mean, p50, p90, min, max (đơn vị: giây, làm tròn 3 chữ số)."""
    if not values:
        return {"count": 0, "mean_s": 0.0, "p50_s": 0.0, "p90_s": 0.0, "min_s": 0.0, "max_s": 0.0}
    ordered = sorted(values)
    return {
        "count": len(ordered),
        "mean_s": round(sum(ordered) / len(ordered), 3),
        "p50_s": round(percentile(ordered, 50), 3),
        "p90_s": round(percentile(ordered, 90), 3),
        "min_s": round(ordered[0], 3),
        "max_s": round(ordered[-1], 3),
    }


def make_latency_observer(
    transcript: TranscriptLogger,
    clock: Callable[[], float] = time.perf_counter,
):
    """Tạo Pipecat ``BaseObserver`` đo thời gian từ UserStoppedSpeaking → BotStartedSpeaking."""
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import BaseObserver, FramePushed

    class TurnLatencyObserver(BaseObserver):
        def __init__(self) -> None:
            super().__init__()
            self._transcript = transcript
            self._clock = clock
            self._user_stopped_at: float | None = None
            self._turn = 0
            self.latencies: list[float] = []

        async def on_push_frame(self, data: FramePushed) -> None:
            if not getattr(data, "first_push", True):
                return
            frame = data.frame
            if isinstance(frame, UserStoppedSpeakingFrame):
                self._user_stopped_at = self._clock()
            elif isinstance(frame, BotStartedSpeakingFrame) and self._user_stopped_at is not None:
                latency_s = round(max(0.0, self._clock() - self._user_stopped_at), 3)
                self._user_stopped_at = None
                self._turn += 1
                self.latencies.append(latency_s)
                self._transcript.write(
                    "latency",
                    f"turn {self._turn}",
                    turn=self._turn,
                    latency_s=latency_s,
                )

    return TurnLatencyObserver()
