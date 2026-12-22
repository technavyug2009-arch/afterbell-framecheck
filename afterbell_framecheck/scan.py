"""Inspect decoded frames for short dark-flash and possible-freeze candidates.

No file is modified. A finding is a review candidate, not proof of a defect.
"""
from __future__ import annotations
from fractions import Fraction
from pathlib import Path
from statistics import median
from typing import Iterable, Sequence
import json
import math
import shutil
import subprocess

WIDTH, HEIGHT = 54, 96
FRAME_BYTES = WIDTH * HEIGHT
DEFAULT_MAX_SECONDS = 180
MAX_SECONDS = 300
MAX_FPS = 120

def _run(args: list[str], timeout: int = 120) -> bytes:
    try:
        return subprocess.run(
            args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=True, timeout=timeout
        ).stdout
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Video inspection timed out; try a shorter clip.") from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ValueError(detail[-1] if detail else "Could not decode the video.") from exc

def _number(value: object) -> float | None:
    try:
        x = float(value)
        return x if math.isfinite(x) and x > 0 else None
    except (TypeError, ValueError):
        return None

def _fps(value: object) -> float | None:
    try:
        x = float(Fraction(str(value)))
        return x if math.isfinite(x) and x > 0 else None
    except (ValueError, ZeroDivisionError):
        return None

def _spans(mask: Sequence[bool]) -> Iterable[tuple[int, int]]:
    start = None
    for i, flag in enumerate(mask):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            yield start, i - 1
            start = None
    if start is not None:
        yield start, len(mask) - 1

def _mean_change(a: bytes, b: bytes) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)

def analyze_frames(frames: Sequence[bytes], timestamps: Sequence[float], *,
                   end_time: float | None = None) -> list[dict]:
    """Analyze equal-size grayscale frames using monotonic relative timestamps."""
    if len(frames) < 4 or len(frames) != len(timestamps):
        raise ValueError("At least four frames with matching timestamps are required.")
    pixels = len(frames[0])
    if not pixels or any(len(frame) != pixels for frame in frames):
        raise ValueError("Frames must have equal nonzero lengths.")
    if any(not math.isfinite(t) for t in timestamps):
        raise ValueError("Timestamps must be finite.")
    if timestamps[0] < 0 or any(b <= a for a, b in zip(timestamps, timestamps[1:])):
        raise ValueError("Timestamps must be strictly increasing and nonnegative.")
    if end_time is None:
        end_time = timestamps[-1] + median(b-a for a,b in zip(timestamps,timestamps[1:]))
    if not math.isfinite(end_time) or end_time <= timestamps[-1]:
        raise ValueError("Clip end must exceed the final frame timestamp.")
    ends = list(timestamps[1:]) + [end_time]
    dark = [(sum(x <= 23 for x in f) / pixels > 0.985) and
            (sum(f) / pixels < 24) for f in frames]
    bright = [sum(x >= 46 for x in f) / pixels > 0.18 for f in frames]
    results = []
    def emit(kind: str, a: int, b: int, reason: str) -> None:
        results.append({
            "kind": kind, "start_seconds": round(timestamps[a], 3),
            "end_seconds": round(ends[b], 3), "first_frame": a,
            "last_frame": b, "frames": b-a+1, "reason": reason
        })
    for a, b in _spans(dark):
        length = ends[b] - timestamps[a]
        if (a >= 2 and b < len(frames)-2 and length <= 0.13
                and all(bright[a-2:a]) and all(bright[b+1:b+3])
                and _mean_change(frames[a-1], frames[b+1]) <= 11):
            emit("possible_dark_flash", a, b, "Brief nearly-black span between similar bright frames.")
        elif length >= 0.5:
            emit("dark_span", a, b, "Nearly-black section lasting at least 0.5 seconds; may be intentional.")
    low_change = [
        not dark[i] and not dark[i+1] and _mean_change(frames[i], frames[i+1]) < 0.10
        for i in range(len(frames)-1)
    ]
    for a, b in _spans(low_change):
        last = b+1
        if ends[last] - timestamps[a] >= 1.25:
            emit("possible_freeze", a, last, "Very little grayscale pixel change for at least 1.25 seconds.")
    return sorted(results, key=lambda item: (item["start_seconds"], item["kind"]))

def scan_video(path: str | Path, *, max_seconds: int = DEFAULT_MAX_SECONDS) -> dict:
    """Decode a local clip and return a JSON-compatible report without modifying it."""
    file = Path(path).expanduser().resolve()
    if not file.is_file():
        raise ValueError("Input must be an existing video file.")
    if type(max_seconds) is not int or not 1 <= max_seconds <= MAX_SECONDS:
        raise ValueError(f"max_seconds must be between 1 and {MAX_SECONDS}.")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise ValueError("Install FFmpeg and FFprobe and put both on PATH.")
    probe = json.loads(_run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,avg_frame_rate,r_frame_rate,duration:format=duration",
        "-of", "json", str(file)
    ], 20))
    streams = probe.get("streams") or []
    if not streams:
        raise ValueError("File does not contain a video stream.")
    stream = streams[0]
    duration = _number(stream.get("duration")) or _number(probe.get("format", {}).get("duration"))
    fps = _fps(stream.get("avg_frame_rate")) or _fps(stream.get("r_frame_rate"))
    if duration is None or fps is None:
        raise ValueError("Could not determine clip duration and frame rate.")
    if duration > max_seconds + 0.05:
        raise ValueError(f"Clip exceeds the {max_seconds}-second review limit. Split it into shorter clips.")
    if fps > MAX_FPS:
        raise ValueError(f"Frame rates above {MAX_FPS} fps are not supported.")
    vf = f"scale={WIDTH}:{HEIGHT}:flags=area,format=gray"
    raw = _run([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(file),
        "-map", "0:v:0", "-an", "-sn", "-dn", "-t", str(max_seconds + 0.1),
        "-vf", vf, "-fps_mode", "passthrough", "-f", "rawvideo", "-"
    ])
    if len(raw) % FRAME_BYTES:
        raise ValueError("Decoded video has an incomplete frame.")
    count = len(raw) // FRAME_BYTES
    if not 4 <= count <= max_seconds * MAX_FPS + MAX_FPS:
        raise ValueError("Decoded frame count falls outside the supported review range.")
    frames = [raw[i:i+FRAME_BYTES] for i in range(0, len(raw), FRAME_BYTES)]
    # Actual frame timestamps are especially important for variable-frame-rate clips.
    timing = "estimated_from_average_fps"
    stamps = [i/fps for i in range(count)]
    end = count/fps
    try:
        info = json.loads(_run([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
            "-show_entries", "frame=best_effort_timestamp_time", "-of", "json", str(file)
        ], 60))
        times = [float(f["best_effort_timestamp_time"]) for f in info.get("frames", [])]
        if len(times) == count and all(math.isfinite(t) for t in times) and all(b>a for a,b in zip(times,times[1:])):
            stamps = [t-times[0] for t in times]
            step = median(b-a for a,b in zip(stamps,stamps[1:]))
            if abs(duration - (stamps[-1]+step)) < max(0.1, 2*step):
                end = duration
            else:
                end = stamps[-1]+step
            if end > stamps[-1]:
                timing = "decoded_frame_timestamps"
            else:
                stamps, end = [i/fps for i in range(count)], count/fps
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        pass
    findings = analyze_frames(frames, stamps, end_time=end)
    summary: dict[str,int] = {}
    for item in findings:
        summary[item["kind"]] = summary.get(item["kind"], 0)+1
    return {
        "schema_version": 1, "file_name": file.name,
        "width": stream.get("width"), "height": stream.get("height"),
        "average_fps": round(fps, 6), "frame_count": count,
        "duration_seconds": round(end, 3), "timing": timing,
        "summary": summary, "findings": findings,
        "note": "Review candidates only. Intentional holds and fades can be flagged; this does not assess whole-video animation quality."
    }
