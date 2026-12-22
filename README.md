<div align="center">

# Afterbell FrameCheck

**Catch export glitches before your animation reaches an audience.**

`v0.1.0` · `Python 3.10+` · `FFmpeg` · `Offline` · `Read-only`

An independent video quality-checking tool from the **Afterbell Studio / Pacifier AI** project.

</div>

## Why FrameCheck?

A successful render isn't always a clean render. FrameCheck looks at decoded video frames and highlights timestamps worth reviewing, so creators can catch possible visual glitches before publishing.

| Local first | Creator friendly | Automation ready |
| --- | --- | --- |
| No API keys or network required | Clear timestamps and human-readable output | JSON reports and optional nonzero exit codes |

**Validated locally:** seven automated tests and 2,952 decoded frames across two existing Afterbell animation exports.

> Release-preparation draft. The source is in a private review repository and has not been publicly released. The proposed license needs the rights holder's review before distribution.

## What it checks

- A very short nearly-black interval surrounded by similar bright frames (possible dark flash).
- Longer almost-black runs that may be intentional fades.
- Frames with unusually little pixel change for 1.25 seconds or more (possible freeze).
- Decoded frame count and playback timing. When available, timing uses actual decoded frame timestamps; otherwise it reports that average-rate timing is estimated.

FrameCheck does **not** claim to judge animation quality, facial acting, clipping, audio sync, copyright, or story pacing. Intentional title cards, slow-motion shots, fades and still compositions may be flagged. A candidate is a prompt for manual review. The tool never repairs or replaces the original video.

## Run locally

Requirements: Python 3.10 or newer and FFmpeg/FFprobe on your PATH. No API key, network calls, NumPy or paid service required. The project does not bundle FFmpeg.

From the repository directory:

```shell
python3 -m afterbell_framecheck my-short.mp4
python3 -m afterbell_framecheck my-short.mp4 --json
python3 -m afterbell_framecheck my-short.mp4 --report review.json
python3 -m afterbell_framecheck my-short.mp4 --fail-on-findings
```

Default limit: 180 seconds per clip. Set `--max-seconds` to an integer from 1 through 300 if needed. The tool refuses to overwrite an existing report.

## Example output

```json
{
  "schema_version": 1,
  "file_name": "example.mp4",
  "duration_seconds": 5.0,
  "frame_count": 120,
  "timing": "decoded_frame_timestamps",
  "summary": {"possible_dark_flash": 1},
  "findings": [{
    "kind": "possible_dark_flash",
    "start_seconds": 1.0,
    "end_seconds": 1.042,
    "first_frame": 24,
    "last_frame": 24
  }]
}
```

This abbreviated JSON is illustrative. Real reports add dimensions, FPS, reasons, and a note about limitations.

Exit codes: 0 for a successful scan; 1 for invalid input or decoding problems; 2 when `--fail-on-findings` is set and candidates are detected.

## Tests

```shell
python3 -m unittest discover -s tests -v
```

The integration test creates an original synthetic video in a temporary directory and tests real decoding. It verifies the video is not changed.

## Project scope

Only a standalone source implementation and synthetic tests are included. No Afterbell film masters, private projects, user data, credentials, Pacifier AI internals beyond the public-intended scanner concept, or third-party assets are distributed here. See CONTRIBUTING.md and the proposed licensing text.

## Roadmap

1. Validate thresholds across different frame rates and source formats.
2. Collect reproducible false-positive and false-negative reports using synthetic or contributor-owned fixtures.
3. Optional machine-readable output for CI pipelines.
4. Add opt-in reports for resolution/aspect-ratio validation and duplicate frame analysis after testing.
