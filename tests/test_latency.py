"""Unit test cho bài nâng cao C: TurnLatencyObserver và lệnh voice-agent latency."""

from __future__ import annotations

from types import SimpleNamespace

from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame

from voice_agent.cli import main as cli_main
from voice_agent.latency import extract_latencies, make_latency_observer, summarize_latencies
from voice_agent.transcript import TranscriptLogger, read_transcript


async def test_turn_latency_observer_records_turns_and_ignores_duplicates(tmp_path):
    ticks = iter([10.0, 11.25, 20.0, 21.80])
    transcript = TranscriptLogger("lat1", log_dir=tmp_path)
    observer = make_latency_observer(transcript, clock=lambda: next(ticks))

    # Greeting trước khi người dùng nói không được tính là một lượt latency.
    await observer.on_push_frame(SimpleNamespace(frame=BotStartedSpeakingFrame(), first_push=True))
    assert observer.latencies == []

    # Lượt 1: user dừng nói lúc 10.0s, bot bắt đầu nói lúc 11.25s -> 1.25s.
    await observer.on_push_frame(SimpleNamespace(frame=UserStoppedSpeakingFrame(), first_push=True))
    # Frame lặp lại trong pipeline (first_push=False) phải bị bỏ qua.
    await observer.on_push_frame(
        SimpleNamespace(frame=UserStoppedSpeakingFrame(), first_push=False)
    )
    await observer.on_push_frame(SimpleNamespace(frame=BotStartedSpeakingFrame(), first_push=True))

    # Lượt 2: 20.0s -> 21.80s -> 1.80s.
    await observer.on_push_frame(SimpleNamespace(frame=UserStoppedSpeakingFrame(), first_push=True))
    await observer.on_push_frame(SimpleNamespace(frame=BotStartedSpeakingFrame(), first_push=True))

    assert observer.latencies == [1.25, 1.8]
    rows = read_transcript(transcript.path)
    assert len(rows) == 2
    assert rows[0]["role"] == "latency" and rows[0]["turn"] == 1 and rows[0]["latency_s"] == 1.25
    assert rows[1]["role"] == "latency" and rows[1]["turn"] == 2 and rows[1]["latency_s"] == 1.8


def test_summarize_latencies_computes_mean_p50_p90():
    stats = summarize_latencies([1.0, 1.5, 2.0, 2.5, 3.0])
    assert stats["count"] == 5
    assert stats["mean_s"] == 2.0
    assert stats["p50_s"] == 2.0
    assert stats["p90_s"] == 2.8
    assert stats["min_s"] == 1.0
    assert stats["max_s"] == 3.0


def test_cli_latency_command(tmp_path, capsys):
    log = TranscriptLogger("latcli", log_dir=tmp_path)
    log.write("user", "mấy giờ mở cửa")
    log.write("latency", "turn 1", turn=1, latency_s=1.4)
    log.write("latency", "turn 2", turn=2, latency_s=2.2)
    log.write("latency", "turn 3", turn=3, latency_s=1.8)

    assert extract_latencies([log.path]) == [1.4, 2.2, 1.8]
    code = cli_main(["latency", str(log.path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Turns : 3" in out
    assert "Mean  : 1.800s" in out
    assert "P90   : 2.120s" in out


def test_cli_latency_fails_on_missing_or_empty_file(tmp_path):
    empty = TranscriptLogger("empty", log_dir=tmp_path)
    empty.write("user", "xin chào")
    assert cli_main(["latency", str(empty.path)]) == 1
    assert cli_main(["latency", str(tmp_path / "does-not-exist.jsonl")]) == 1
