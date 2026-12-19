"""Live checks against Modulate's API. Skipped unless VELMA_API_KEY is set in the environment.

Reads fixtures from ../fixtures or fixtures/. Asserts structure only.
"""

import os
from pathlib import Path

import pytest

from velma_mcp import server

pytestmark = pytest.mark.skipif(
    not os.environ.get("VELMA_API_KEY"), reason="VELMA_API_KEY is not set"
)

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = next((p for p in (ROOT.parent / "fixtures", ROOT / "fixtures") if p.is_dir()), None)


@pytest.fixture(autouse=True)
def fixtures_dir(monkeypatch):
    if FIXTURES is not None:
        monkeypatch.setenv("VELMA_MCP_BASE_PATH", str(FIXTURES))
    monkeypatch.setenv("VELMA_MCP_OUTPUT_MODE", "files")
    return FIXTURES


def need(name):
    if FIXTURES is None:
        pytest.skip("no fixtures folder found")
    if not (FIXTURES / name).is_file():
        pytest.skip(f"fixture {name} missing")
    return name


@pytest.mark.parametrize("name", ["synthetic-1.wav", "real-1.wav"])
async def test_live_synthetic(name):
    out = await server.detect_synthetic_voice(need(name))
    assert {"summary", "frames", "filename", "duration_ms"} <= out.keys()
    assert out["frames"]
    assert all(f["verdict"] in {"synthetic", "non-synthetic", "no-content"} for f in out["frames"])
    assert out["summary"]["majority_verdict"] in {"synthetic", "non-synthetic", "tie", None}


async def test_live_music():
    out = await server.detect_ai_music(need("music-1.wav"))
    assert out["primary_verdict"] in {"ai-vocal-music", "ai-instrumental", "not-ai-music"}
    assert {"duration_s", "latency_ms", "windows"} <= out.keys()


async def test_live_transcribe():
    out = await server.transcribe_audio(need("pii-speech.wav"))
    assert {"text", "duration_ms", "utterances"} <= out.keys()


async def test_live_redact():
    out = await server.redact_audio(need("pii-speech.wav"))
    assert {"text", "utterances", "redaction_ranges", "duration_ms"} <= out.keys()
    saved = Path(out["redacted_audio_path"])
    assert saved.is_file() and saved.stat().st_size > 0
    saved.unlink()


async def test_live_analyze_conversation():
    out = await server.analyze_conversation(need("pii-speech.wav"))
    assert {"summary", "topics", "behaviors_count", "raw"} <= out.keys()
    assert "clips" in out["raw"]


async def test_live_detect_emotion():
    out = await server.detect_emotion(need("pii-speech.wav"))
    assert {"emotion", "time_series"} <= out.keys()
    assert isinstance(out["emotion"], str) and isinstance(out["time_series"], list)


async def test_live_detect_accent():
    out = await server.detect_accent(need("pii-speech.wav"))
    assert {"accent", "time_series"} <= out.keys()
    assert isinstance(out["accent"], str) and isinstance(out["time_series"], list)


@pytest.mark.parametrize("name", ["pii-speech.wav", "real-1.wav"])
async def test_live_detect_language(name):
    out = await server.detect_language(need(name))
    assert {"predicted_language", "predicted_language_code", "confidence", "duration_ms"} <= out.keys()
    assert 0.0 <= out["confidence"] <= 1.0


@pytest.mark.parametrize("name", ["synthetic-1.wav", "music-1.wav"])
async def test_live_detect_audio_events(name):
    out = await server.detect_audio_events(need(name))
    assert {"probs", "duration_ms", "top_event"} <= out.keys()
    assert isinstance(out["probs"], dict)
    assert all(0.0 <= v <= 1.0 for v in out["probs"].values())


@pytest.mark.parametrize("name", ["music-1.wav", "pii-speech.wav"])
async def test_live_classify_music_speech(name):
    out = await server.classify_music_speech(need(name))
    assert {"primary_label", "music_pct", "speech_pct", "duration_s", "frames"} <= out.keys()
    assert out["primary_label"] in {"music", "speech", "neither", "unknown"}
    assert all({"start_time_ms", "music_prob", "speech_prob"} <= f.keys() for f in out["frames"])


async def test_live_transcribe_english_fast():
    out = await server.transcribe_english_fast(need("pii-speech.wav"))
    assert {"text", "duration_ms"} <= out.keys()


async def test_live_transcribe_english_fast_options():
    out = await server.transcribe_english_fast(
        need("pii-speech.wav"), speaker_diarization=True, time_stamps=True
    )
    assert {"text", "duration_ms"} <= out.keys()
    assert "utterances" in out
    assert "words" in out or "words_unavailable" in out


async def test_live_transcribe_multilingual_fast():
    out = await server.transcribe_multilingual_fast(need("pii-speech.wav"))
    assert {"text", "duration_ms", "language"} <= out.keys()


async def test_live_list_triage_presets():
    out = await server.list_triage_presets()
    assert out and isinstance(out, list)
    assert all(isinstance(p["identifier"], str) and isinstance(p["short_description"], str) for p in out)
