"""Transcribe an earnings call recording with a time for every segment and word.

Usage:
    python -m ect.transcribe AUDIO --call data/TICKER/DATE/call.json [--model small.en] [--offset SECONDS]

AUDIO is any file ffmpeg can read (mp3, m4a, mp4, wav). The result is written next to
call.json as transcript.json. Each segment carries `start_s`/`end_s` (seconds into the
recording) and `start_et`/`end_et` (wall-clock US/Eastern), using call.json's
`start_et` as the moment the recording begins plus --offset (seconds of hold music or
silence to skip before the call proper starts; a negative value means the recording
began after the call started).
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")


def transcribe(audio: Path, model_name: str = "small.en") -> list[dict]:
    from faster_whisper import WhisperModel  # heavy import, only when needed

    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _info = model.transcribe(str(audio), word_timestamps=True, vad_filter=True)
    out = []
    for s in segments:
        out.append(
            {
                "start_s": round(s.start, 2),
                "end_s": round(s.end, 2),
                "text": s.text.strip(),
                "words": [{"w": w.word, "s": round(w.start, 2), "e": round(w.end, 2)} for w in (s.words or [])],
            }
        )
    return out


def stamp(segments: list[dict], recording_start: datetime) -> list[dict]:
    for s in segments:
        s["start_et"] = (recording_start + timedelta(seconds=s["start_s"])).strftime("%H:%M:%S")
        s["end_et"] = (recording_start + timedelta(seconds=s["end_s"])).strftime("%H:%M:%S")
    return segments


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio", type=Path)
    ap.add_argument("--call", type=Path, required=True, help="call.json with date and start_et")
    ap.add_argument("--model", default="small.en")
    ap.add_argument("--offset", type=float, default=0.0)
    a = ap.parse_args(argv)
    call = json.loads(a.call.read_text())
    start = datetime.fromisoformat(f"{call['date']}T{call['start_et']}").replace(tzinfo=ET)
    rec_start = start - timedelta(seconds=a.offset)
    segs = stamp(transcribe(a.audio, a.model), rec_start)
    out = a.call.parent / "transcript.json"
    out.write_text(json.dumps({"source": str(a.audio.name), "model": a.model,
                               "recording_start_et": rec_start.isoformat(), "segments": segs}, indent=1))
    print(f"{len(segs)} segments -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
